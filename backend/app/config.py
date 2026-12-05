from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET = "dev-only-insecure-secret-change-me"


class Settings(BaseSettings):
    """All configuration comes from environment variables (or a .env file)."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"  # development | test | production
    database_url: str = "postgresql+psycopg://localhost:5432/preptrack"

    jwt_secret: str = DEFAULT_SECRET
    jwt_expire_minutes: int = 60 * 24 * 7
    cookie_name: str = "preptrack_session"
    cookie_secure: bool = False
    cors_origins: list[str] = []

    # LLM provider: any OpenAI-compatible Chat Completions endpoint (Groq by default).
    llm_provider: str = "openai_compatible"
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_api_key: str = ""
    llm_model: str = "openai/gpt-oss-120b"
    llm_timeout_seconds: float = 90.0
    llm_json_mode: bool = True
    llm_temperature: float = 0.4
    llm_rate_limit_per_hour: int = 30

    max_resume_mb: float = 5.0
    max_resume_pages: int = 10
    max_resume_chars: int = 30_000

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, v: str) -> str:
        # Managed Postgres hosts hand out postgres:// or postgresql:// URLs; SQLAlchemy needs the driver named.
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v

    @model_validator(mode="after")
    def check_production(self):
        if self.app_env == "production":
            if self.jwt_secret == DEFAULT_SECRET or len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET must be set to a random value of at least 32 characters in production")
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production (serve over HTTPS)")
        return self

    @property
    def llm_configured(self) -> bool:
        # Local servers such as Ollama need no key; hosted ones do.
        return bool(self.llm_model and self.llm_base_url and (self.llm_api_key or "localhost" in self.llm_base_url or "127.0.0.1" in self.llm_base_url or "ollama" in self.llm_base_url))


@lru_cache
def get_settings() -> Settings:
    return Settings()
