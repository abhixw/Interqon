import os

os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://localhost:5432/preptrack_test")
os.environ["APP_ENV"] = "test"
os.environ["LLM_API_KEY"] = ""
os.environ["LLM_RATE_LIMIT_PER_HOUR"] = "1000"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.content.loader import seed  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.deps import llm_rate_limiter  # noqa: E402
from app.main import app  # noqa: E402
from app.routers.auth import login_limiter  # noqa: E402
from app.services.llm import get_llm, optional_llm  # noqa: E402

from .fake_llm import FakeLLM  # noqa: E402

USER_TABLES = "collection_items, collections, bookmarks, generated_questions, generation_runs, resumes, topic_progress, users"


@pytest.fixture(scope="session", autouse=True)
def database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield


@pytest.fixture(autouse=True)
def clean_user_data():
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {USER_TABLES} RESTART IDENTITY CASCADE"))
    llm_rate_limiter.reset()
    login_limiter.reset()
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def fake_llm():
    llm = FakeLLM()
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[optional_llm] = lambda: llm
    return llm


def make_client() -> TestClient:
    c = TestClient(app)
    c.headers.update({"X-Requested-With": "XMLHttpRequest"})
    return c


def register(client: TestClient, email="asha@example.com", name="Asha", password="pass1234"):
    r = client.post("/api/auth/register", json={"email": email, "name": name, "password": password})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def client():
    c = make_client()
    register(c)
    return c


@pytest.fixture
def other_client():
    c = make_client()
    register(c, email="ravi@example.com", name="Ravi")
    return c
