def test_subjects_and_topic_navigation(client):
    subjects = client.get("/api/subjects").json()
    assert [s["slug"] for s in subjects][:3] == ["oops", "dbms", "dsa"]
    assert len(subjects) == 10
    oops = client.get("/api/subjects/oops").json()
    assert oops["topic_count"] == len(oops["topics"]) == 12

    first = client.get("/api/subjects/oops/topics/classes-and-objects").json()
    assert first["prev"] is None and first["next"]["slug"] == "inheritance"
    assert first["questions"] and first["status"] == "pending"

    last = client.get(f"/api/subjects/oops/topics/{oops['topics'][-1]['slug']}").json()
    assert last["next"]["subject_slug"] == "dbms"  # navigation continues into the next subject

    assert client.get("/api/subjects/nope").status_code == 404
    assert client.get("/api/subjects/oops/topics/nope").status_code == 404


def test_dsa_problems_have_full_structure(client):
    topic = client.get("/api/subjects/dsa/topics/arrays").json()
    problem = next(q for q in topic["questions"] if q["kind"] == "problem")
    for field in ("statement", "brute", "optimized", "algorithm", "time", "space"):
        assert problem["details"][field]
    assert problem["example"]  # code


def test_sql_queries_have_outputs(client):
    topic = client.get("/api/subjects/sql/topics/ranking-functions").json()
    q = next(q for q in topic["questions"] if q["prompt"] == "Find the Nth highest salary")
    assert "DENSE_RANK" in q["example"] and "82000" in q["details"]["output"]


def test_completion_progress_and_dashboard(client):
    topics = client.get("/api/subjects/dbms").json()["topics"]
    for t in topics[:4]:
        r = client.put(f"/api/progress/topics/{t['id']}", json={"status": "completed"})
        assert r.status_code == 200 and r.json()["completed_at"]
    dbms = next(s for s in client.get("/api/subjects").json() if s["slug"] == "dbms")
    assert dbms["completed_count"] == 4 and dbms["progress"] == round(4 * 100 / len(topics))

    client.put(f"/api/progress/topics/{topics[0]['id']}", json={"status": "pending"})
    dash = client.get("/api/dashboard").json()
    assert dash["totals"]["completed"] == 3
    assert dash["totals"]["pending"] == dash["totals"]["topics"] - 3
    assert client.put("/api/progress/topics/999999", json={"status": "completed"}).status_code == 404
    assert client.put(f"/api/progress/topics/{topics[0]['id']}", json={"status": "done"}).status_code == 422


def test_continue_learning_and_recent(client):
    dash = client.get("/api/dashboard").json()
    assert dash["continue_learning"]["slug"] == "classes-and-objects"  # nothing viewed yet
    client.get("/api/subjects/os/topics/deadlocks")
    dash = client.get("/api/dashboard").json()
    assert dash["recent"][0]["slug"] == "deadlocks"
    assert dash["continue_learning"]["slug"] == "deadlocks"
    client.put(f"/api/progress/topics/{dash['recent'][0]['id']}", json={"status": "completed"})
    dash = client.get("/api/dashboard").json()
    assert dash["continue_learning"]["slug"] == "classes-and-objects"


def test_bookmarks_topics_and_questions(client):
    topic = client.get("/api/subjects/cn/topics/tcp-vs-udp").json()
    qid = topic["questions"][0]["id"]
    assert client.post(f"/api/bookmarks/topics/{topic['id']}").json() == {"bookmarked": True}
    assert client.post(f"/api/bookmarks/topics/{topic['id']}").json() == {"bookmarked": True}  # idempotent
    assert client.post(f"/api/bookmarks/questions/{qid}").json() == {"bookmarked": True}

    b = client.get("/api/bookmarks").json()
    assert [x["topic"]["slug"] for x in b["topics"]] == ["tcp-vs-udp"]
    assert b["questions"][0]["question"]["subject_slug"] == "cn"
    again = client.get("/api/subjects/cn/topics/tcp-vs-udp").json()
    assert again["bookmarked"] and again["questions"][0]["bookmarked"]

    assert client.delete(f"/api/bookmarks/topics/{topic['id']}").json() == {"bookmarked": False}
    assert client.get("/api/bookmarks").json()["topics"] == []
    assert client.post("/api/bookmarks/topics/999999").status_code == 404
    assert client.post("/api/bookmarks/topics/abc").status_code == 404


def test_progress_is_per_user(client, other_client):
    t = client.get("/api/subjects/oops").json()["topics"][0]
    client.put(f"/api/progress/topics/{t['id']}", json={"status": "completed"})
    client.post(f"/api/bookmarks/topics/{t['id']}")
    other = other_client.get("/api/subjects/oops").json()
    assert other["completed_count"] == 0 and other["bookmarked_count"] == 0


def test_search_and_filters(client):
    hits = client.get("/api/search", params={"q": "three-way handshake"}).json()["hits"]
    assert any(h["type"] == "topic" and h["topic_slug"] == "tcp-three-way-handshake" for h in hits)

    hits = client.get("/api/search", params={"q": "deadlock", "subject": "os"}).json()["hits"]
    assert hits and all(h["subject_slug"] == "os" for h in hits)

    hits = client.get("/api/search", params={"q": "index", "difficulty": "Hard", "type": "question"}).json()["hits"]
    assert hits and all(h["difficulty"] == "Hard" and h["type"] == "question" for h in hits)

    t = client.get("/api/subjects/os/topics/thrashing").json()
    client.post(f"/api/bookmarks/topics/{t['id']}")
    hits = client.get("/api/search", params={"bookmarked": "true", "type": "topic"}).json()["hits"]
    assert [h["topic_slug"] for h in hits] == ["thrashing"]

    client.put(f"/api/progress/topics/{t['id']}", json={"status": "completed"})
    hits = client.get("/api/search", params={"status": "completed"}).json()["hits"]
    assert {h["topic_slug"] for h in hits if h["type"] == "topic"} == {"thrashing"}

    assert client.get("/api/search", params={"q": ""}).json()["total"] == 0
