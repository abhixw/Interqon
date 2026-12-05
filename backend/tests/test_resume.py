from .pdfgen import SAMPLE_RESUME, make_pdf


def upload(client, lines=SAMPLE_RESUME, name="resume.pdf"):
    return client.post("/api/resumes", files={"file": (name, make_pdf(lines), "application/pdf")})


def test_upload_validation(client, fake_llm):
    r = client.post("/api/resumes", files={"file": ("resume.txt", b"hello", "text/plain")})
    assert r.status_code == 400
    r = client.post("/api/resumes", files={"file": ("resume.pdf", b"not a pdf", "application/pdf")})
    assert r.status_code == 400 and "isn't a PDF" in r.json()["detail"]
    r = upload(client, lines=["Hi"])
    assert r.status_code == 400 and "scanned" in r.json()["detail"]
    big = b"%PDF-1.4\n" + b"0" * (6 * 1024 * 1024)
    r = client.post("/api/resumes", files={"file": ("big.pdf", big, "application/pdf")})
    assert r.status_code == 413


def test_analysis_is_grounded_in_resume(client, fake_llm):
    r = upload(client)
    assert r.status_code == 201, r.text
    resume = r.json()
    assert resume["status"] == "analyzed" and resume["error"] == ""
    a = resume["analysis"]

    langs = {t["name"] for t in a["skills"]["languages"]}
    assert {"Python", "JavaScript", "SQL"} <= langs
    frameworks = {t["name"] for t in a["skills"]["frameworks"]}
    assert {"FastAPI", "React", "Celery"} <= frameworks

    # Invented employer, project and achievement are dropped
    assert [e["organization"] for e in a["experience"]] == ["Acme Payments"]
    assert [p["name"] for p in a["projects"]] == ["StudyBuddy"]
    assert a["achievements"] == ["Winner, Smart India Hackathon 2024"]
    # Invented technologies and highlights are removed from surviving items
    assert "Kubernetes" not in a["experience"][0]["technologies"]
    assert "MongoDB" not in a["projects"][0]["technologies"]
    assert all("Google" not in h for h in a["experience"][0]["highlights"])
    assert a["dropped_items"] >= 3
    assert "Priya Sharma" in resume["text"]


def test_generate_questions_and_grounding_labels(client, fake_llm):
    rid = upload(client).json()["id"]
    r = client.post(f"/api/resumes/{rid}/generate", json={"count": 6})
    assert r.status_code == 201, r.text
    qs = r.json()["questions"]
    texts = " ".join(q["question"] for q in qs)
    assert "Kubernetes" not in texts and "favourite colour" not in texts
    assert len(qs) == 3

    by_cat = {q["category"]: q for q in qs}
    assert by_cat["project"]["grounding"] == "resume"
    assert "JWT authentication" in by_cat["project"]["evidence"]
    assert by_cat["cross_tech"]["grounding"] == "inferred"  # fabricated evidence was rejected
    assert by_cat["cross_tech"]["evidence"] == ""
    assert by_cat["technology"]["technologies"] == ["Redis"]

    # Regenerate creates a second run; earlier questions are kept
    r2 = client.post(f"/api/resumes/{rid}/generate", json={"count": 6})
    assert r2.status_code == 201
    detail = client.get(f"/api/resumes/{rid}").json()
    assert len(detail["runs"]) == 2 and detail["question_count"] == 6
    latest = client.get(f"/api/resumes/{rid}/questions", params={"run_id": r2.json()["run"]["id"]}).json()
    assert len(latest) == 3
    inferred = client.get(f"/api/resumes/{rid}/questions", params={"grounding": "inferred"}).json()
    assert len(inferred) == 2


def test_question_tracking_bookmarks_collections_followups(client, fake_llm):
    rid = upload(client).json()["id"]
    q = client.post(f"/api/resumes/{rid}/generate", json={"count": 6}).json()["questions"][0]

    assert client.patch(f"/api/generated/{q['id']}", json={"completed": True}).json()["completed"] is True
    assert client.post(f"/api/bookmarks/generated/{q['id']}").json() == {"bookmarked": True}
    assert client.get("/api/bookmarks").json()["generated"][0]["question"]["id"] == q["id"]

    col = client.post("/api/collections", json={"name": "Auth deep dive"}).json()
    assert client.post("/api/collections", json={"name": "Auth deep dive"}).status_code == 409
    assert client.post(f"/api/collections/{col['id']}/items/{q['id']}").json()["item_count"] == 1
    detail = client.get(f"/api/collections/{col['id']}").json()
    assert detail["items"][0]["id"] == q["id"] and detail["completed_count"] == 1
    assert client.get("/api/generated", params={"bookmarked": "true"}).json()[0]["collection_ids"] == [col["id"]]
    assert client.delete(f"/api/collections/{col['id']}/items/{q['id']}").json()["item_count"] == 0
    assert client.patch(f"/api/collections/{col['id']}", json={"name": "Renamed"}).json()["name"] == "Renamed"

    r = client.post(f"/api/generated/{q['id']}/follow-ups", json={"answer": "I stored a short-lived JWT in memory and a refresh token in an HttpOnly cookie."})
    assert r.status_code == 200
    assert r.json()["answer_follow_ups"] and r.json()["user_answer"].startswith("I stored")

    dash = client.get("/api/dashboard").json()
    assert dash["totals"]["generated_questions"] == 3 and dash["totals"]["generated_completed"] == 1
    assert dash["totals"]["bookmarked_generated"] == 1 and dash["resumes"][0]["id"] == rid

    hits = client.get("/api/search", params={"q": "JWT", "type": "generated"}).json()["hits"]
    assert hits and hits[0]["type"] == "generated"


def test_users_cannot_see_each_others_resume_data(client, other_client, fake_llm):
    rid = upload(client).json()["id"]
    gid = client.post(f"/api/resumes/{rid}/generate", json={"count": 6}).json()["questions"][0]["id"]
    col = client.post("/api/collections", json={"name": "Mine"}).json()["id"]

    assert other_client.get(f"/api/resumes/{rid}").status_code == 404
    assert other_client.get(f"/api/resumes/{rid}/questions").status_code == 404
    assert other_client.post(f"/api/resumes/{rid}/generate", json={}).status_code == 404
    assert other_client.delete(f"/api/resumes/{rid}").status_code == 404
    assert other_client.patch(f"/api/generated/{gid}", json={"completed": True}).status_code == 404
    assert other_client.post(f"/api/bookmarks/generated/{gid}").status_code == 404
    assert other_client.post(f"/api/generated/{gid}/follow-ups", json={"answer": "x" * 20}).status_code == 404
    assert other_client.get(f"/api/collections/{col}").status_code == 404
    other_col = other_client.post("/api/collections", json={"name": "Theirs"}).json()["id"]
    assert other_client.post(f"/api/collections/{other_col}/items/{gid}").status_code == 404
    assert other_client.get("/api/resumes").json() == []
    assert other_client.get("/api/generated").json() == []
    assert other_client.get("/api/search", params={"q": "JWT", "type": "generated"}).json()["total"] == 0
    assert client.get("/api/resumes/not-a-uuid").status_code == 404


def test_delete_resume_cascades(client, fake_llm):
    rid = upload(client).json()["id"]
    gid = client.post(f"/api/resumes/{rid}/generate", json={"count": 6}).json()["questions"][0]["id"]
    client.post(f"/api/bookmarks/generated/{gid}")
    assert client.delete(f"/api/resumes/{rid}").status_code == 204
    assert client.get("/api/resumes").json() == []
    assert client.get("/api/generated").json() == []
    assert client.get("/api/bookmarks").json()["generated"] == []


def test_without_llm_configured(client):
    # No fake LLM: the server has no API key configured.
    r = upload(client)
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "uploaded" and "LLM_API_KEY" in body["error"]
    assert any(t["name"] == "FastAPI" for t in body["analysis"]["skills"]["frameworks"])  # deterministic part still works
    assert body["llm_configured"] is False
    assert client.post(f"/api/resumes/{body['id']}/generate", json={}).status_code == 503
    assert client.post(f"/api/resumes/{body['id']}/analyze").status_code == 503


def test_generate_requires_analysis_and_validates_body(client, fake_llm):
    from app.main import app
    from app.services.llm import optional_llm

    app.dependency_overrides[optional_llm] = lambda: None  # upload without analysis
    rid = upload(client).json()["id"]
    assert client.post(f"/api/resumes/{rid}/generate", json={}).status_code == 409
    assert client.post(f"/api/resumes/{rid}/analyze").json()["status"] == "analyzed"
    assert client.post(f"/api/resumes/{rid}/generate", json={"categories": []}).status_code == 422
    assert client.post(f"/api/resumes/{rid}/generate", json={"count": 99}).status_code == 422


def test_llm_rate_limit(client, fake_llm, monkeypatch):
    from app.config import get_settings

    rid = upload(client).json()["id"]
    monkeypatch.setattr(get_settings(), "llm_rate_limit_per_hour", 2)
    from app.deps import llm_rate_limiter

    llm_rate_limiter.reset()
    assert client.post(f"/api/resumes/{rid}/generate", json={}).status_code == 201
    assert client.post(f"/api/resumes/{rid}/generate", json={}).status_code == 201
    r = client.post(f"/api/resumes/{rid}/generate", json={})
    assert r.status_code == 429 and "Retry-After" in r.headers
