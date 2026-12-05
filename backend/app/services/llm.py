"""Provider-agnostic LLM access.

The app talks to any OpenAI-compatible Chat Completions endpoint (Groq by default;
OpenAI, OpenRouter, Together, Ollama and vLLM work by changing LLM_BASE_URL and
LLM_MODEL). Every call asks for a JSON object and returns it parsed.
To add a provider with a different wire format, implement `LLMClient.complete_json`
and register it in `get_llm`.
"""

import json
import logging
import random
import re
import time
from typing import Protocol

import httpx

from ..config import Settings, get_settings

log = logging.getLogger(__name__)


class LLMError(Exception):
    """The provider failed or returned something unusable."""

    status_code = 502


class LLMNotConfigured(LLMError):
    status_code = 503


class LLMClient(Protocol):
    model: str

    def complete_json(self, system: str, user: str, *, max_tokens: int = 4000) -> dict: ...


def parse_json_object(text: str) -> dict:
    text = text.strip()
    # Strip ```json fences some models add even in JSON mode.
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise LLMError("The AI response wasn't valid JSON.")
        try:
            value = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError("The AI response wasn't valid JSON.") from exc
    if not isinstance(value, dict):
        raise LLMError("The AI response wasn't a JSON object.")
    return value


class OpenAICompatibleClient:
    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None):
        self.base_url = settings.llm_base_url.rstrip("/")
        self.api_key = settings.llm_api_key
        self.model = settings.llm_model
        self.json_mode = settings.llm_json_mode
        self.temperature = settings.llm_temperature
        self._client = httpx.Client(timeout=settings.llm_timeout_seconds, transport=transport)

    def _post(self, payload: dict) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        last_error = "unknown error"
        for attempt in range(3):
            try:
                r = self._client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
            except httpx.TimeoutException:
                last_error = "the AI provider timed out"
            except httpx.HTTPError as exc:
                last_error = f"couldn't reach the AI provider ({exc.__class__.__name__})"
            else:
                if r.status_code == 200:
                    return r.json()
                if r.status_code in (401, 403):
                    raise LLMError("The AI provider rejected the API key. Check LLM_API_KEY.")
                if r.status_code == 400 and self.json_mode and "response_format" in r.text:
                    # Some models don't support JSON mode; fall back to prompt-only JSON.
                    payload = {k: v for k, v in payload.items() if k != "response_format"}
                    self.json_mode = False
                    continue
                if r.status_code not in (408, 409, 429) and r.status_code < 500:
                    log.warning("LLM error %s: %s", r.status_code, r.text[:500])
                    raise LLMError(f"The AI provider returned an error ({r.status_code}).")
                last_error = f"the AI provider is busy ({r.status_code})"
            time.sleep(min(8, (2**attempt) + random.random()))
        raise LLMError(f"Question generation failed because {last_error}. Try again in a minute.")

    def complete_json(self, system: str, user: str, *, max_tokens: int = 4000) -> dict:
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        for attempt in range(2):
            payload = {
                "model": self.model,
                "messages": messages,
                "temperature": self.temperature,
                "max_tokens": max_tokens,
            }
            if self.json_mode:
                payload["response_format"] = {"type": "json_object"}
            data = self._post(payload)
            try:
                content = data["choices"][0]["message"]["content"] or ""
            except (KeyError, IndexError, TypeError) as exc:
                raise LLMError("The AI provider returned an unexpected response.") from exc
            try:
                return parse_json_object(content)
            except LLMError:
                if attempt == 1:
                    raise
                messages = messages + [
                    {"role": "assistant", "content": content[:4000]},
                    {"role": "user", "content": "That was not valid JSON. Reply with only the JSON object, nothing else."},
                ]
        raise LLMError("The AI response wasn't valid JSON.")


def get_llm() -> LLMClient:
    """FastAPI dependency. Tests override it with a fake client."""
    s = get_settings()
    if not s.llm_configured:
        raise LLMNotConfigured(
            "AI features aren't set up on this server. Set LLM_API_KEY (and optionally LLM_BASE_URL and LLM_MODEL) and restart."
        )
    if s.llm_provider == "openai_compatible":
        return OpenAICompatibleClient(s)
    raise LLMNotConfigured(f"Unknown LLM_PROVIDER '{s.llm_provider}'. Use 'openai_compatible'.")


def optional_llm() -> LLMClient | None:
    """Like get_llm, but None when AI isn't configured (used where AI is a bonus step)."""
    try:
        return get_llm()
    except LLMNotConfigured:
        return None
