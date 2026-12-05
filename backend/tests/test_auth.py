from .conftest import make_client, register


def test_register_login_me_logout():
    c = make_client()
    user = register(c)
    assert user["email"] == "asha@example.com"
    assert c.get("/api/auth/me").json()["name"] == "Asha"

    assert c.post("/api/auth/logout").status_code == 204
    assert c.get("/api/auth/me").status_code == 401

    r = c.post("/api/auth/login", json={"email": "ASHA@example.com", "password": "pass1234"})
    assert r.status_code == 200
    assert c.get("/api/auth/me").status_code == 200


def test_session_cookie_is_httponly():
    c = make_client()
    r = c.post("/api/auth/register", json={"email": "x@example.com", "name": "X", "password": "pass1234"})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_duplicate_email_and_bad_login():
    c = make_client()
    register(c)
    r = c.post("/api/auth/register", json={"email": "asha@example.com", "name": "A", "password": "pass1234"})
    assert r.status_code == 409
    r = c.post("/api/auth/login", json={"email": "asha@example.com", "password": "wrongpass1"})
    assert r.status_code == 401
    r = c.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrongpass1"})
    assert r.status_code == 401
    assert r.json()["detail"] == "Email or password is incorrect."


def test_password_rules():
    c = make_client()
    r = c.post("/api/auth/register", json={"email": "a@example.com", "name": "A", "password": "short"})
    assert r.status_code == 422
    r = c.post("/api/auth/register", json={"email": "a@example.com", "name": "A", "password": "onlyletters"})
    assert r.status_code == 422
    assert "letters" in r.json()["detail"]


def test_writes_require_csrf_header():
    c = make_client()
    register(c)
    del c.headers["X-Requested-With"]
    assert c.post("/api/auth/logout").status_code == 403
    assert c.get("/api/auth/me").status_code == 200  # reads are fine


def test_login_rate_limited():
    c = make_client()
    register(c)
    codes = [c.post("/api/auth/login", json={"email": "asha@example.com", "password": "wrong1234"}).status_code for _ in range(11)]
    assert codes[-1] == 429


def test_protected_routes_need_login():
    c = make_client()
    for path in ["/api/subjects", "/api/dashboard", "/api/bookmarks", "/api/resumes", "/api/search?q=tcp"]:
        assert c.get(path).status_code == 401, path


def test_session_endpoint_never_401():
    c = make_client()
    assert c.get("/api/auth/session").json() == {"user": None}
    register(c)
    assert c.get("/api/auth/session").json()["user"]["name"] == "Asha"
