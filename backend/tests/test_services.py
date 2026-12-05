import httpx
import pytest

from app.config import Settings
from app.services import tech_catalog
from app.services.grounding import ResumeIndex
from app.services.llm import LLMError, OpenAICompatibleClient, parse_json_object


def test_catalog_avoids_common_false_positives():
    text = "Next, we go to the Spring 2024 fair. Got a C grade. R&D team. Express your ideas."
    names = tech_catalog.all_names(tech_catalog.detect(text))
    for bad in ["Go", "Spring Boot", "C", "R", "Next.js", "Express.js"]:
        assert bad not in names, bad


def test_catalog_finds_real_skills():
    text = "Languages: C, C++, Go, Java\nFrameworks: Node.js, Express, Next.js, Spring Boot, scikit-learn"
    names = tech_catalog.all_names(tech_catalog.detect(text))
    for good in ["C", "C++", "Go", "Java", "Node.js", "Express.js", "Next.js", "Spring Boot", "scikit-learn"]:
        assert good in names, good


def test_resume_index_support():
    idx = ResumeIndex("Built REST APIs in FastAPI for the refunds dashboard.\nUsed Redis.")
    assert idx.supports("built rest apis in fastapi")
    assert idx.supports("REST APIs built with FastAPI for the refunds dashboard")
    assert not idx.supports("Led a team of 20 engineers at Google")
    assert not idx.supports("")


def test_parse_json_object_variants():
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_object('Sure! {"a": 2} hope that helps') == {"a": 2}
    with pytest.raises(LLMError):
        parse_json_object("[1, 2]")
    with pytest.raises(LLMError):
        parse_json_object("no json here")


def _client(handler, **kw):
    s = Settings(_env_file=None, llm_api_key="k", llm_base_url="https://llm.test/v1", llm_model="m", **kw)
    return OpenAICompatibleClient(s, transport=httpx.MockTransport(handler))


def test_openai_compatible_client_parses_and_sends_json_mode():
    seen = {}

    def handler(request: httpx.Request):
        seen["auth"] = request.headers["authorization"]
        seen["body"] = request.read().decode()
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok": true}'}}]})

    assert _client(handler).complete_json("sys", "user") == {"ok": True}
    assert seen["auth"] == "Bearer k" and '"response_format"' in seen["body"]


def test_openai_compatible_client_bad_key():
    client = _client(lambda r: httpx.Response(401, json={"error": "bad key"}))
    with pytest.raises(LLMError, match="API key"):
        client.complete_json("s", "u")


def test_openai_compatible_client_retries_invalid_json_once():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        content = "not json" if calls["n"] == 1 else '{"fixed": 1}'
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    assert _client(handler).complete_json("s", "u") == {"fixed": 1}
    assert calls["n"] == 2


def test_production_settings_require_secure_config():
    with pytest.raises(ValueError):
        Settings(_env_file=None, app_env="production", jwt_secret="dev-only-insecure-secret-change-me", cookie_secure=True)
    with pytest.raises(ValueError):
        Settings(_env_file=None, app_env="production", jwt_secret="x" * 40, cookie_secure=False)
    Settings(_env_file=None, app_env="production", jwt_secret="x" * 40, cookie_secure=True)
