"""Application settings, read from environment variables (see /.env.example)."""

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_parents = Path(__file__).resolve().parents
REPO_ROOT = _parents[3] if len(_parents) > 3 else Path("/")  # in Docker, DATA_DIR env is used


DEV_JWT_SECRET = "dev-only-insecure-secret-change-me-in-env"
_PLACEHOLDER_SECRETS = {DEV_JWT_SECRET, "replace-with-a-long-random-string-at-least-32-chars"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../../.env"), extra="ignore")

    # APP_ENV=production turns the unsafe development defaults into startup errors (see below).
    app_env: Literal["development", "test", "production"] = "development"
    # Swagger UI / OpenAPI JSON. Default: on outside production, off in production.
    expose_api_docs: bool | None = None

    database_url: str = "postgresql+psycopg://merchantpay:merchantpay@localhost:5433/merchantpay"
    jwt_secret: str = DEV_JWT_SECRET
    jwt_ttl_minutes: int = 480
    cookie_secure: bool = False
    cors_origins: list[str] = ["http://localhost:5173"]
    data_dir: Path = REPO_ROOT / "data"
    timezone: str = "Africa/Algiers"
    # DEMO_TODAY freezes the clock (and therefore the alert windows) for a reproducible demo.
    demo_today: date | None = None

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def api_docs_enabled(self) -> bool:
        return (not self.is_production) if self.expose_api_docs is None else self.expose_api_docs

    @model_validator(mode="after")
    def _refuse_unsafe_production(self) -> "Settings":
        """Fail fast: a production process never starts with development defaults."""
        if not self.is_production:
            return self
        problems = []
        if self.jwt_secret in _PLACEHOLDER_SECRETS or len(self.jwt_secret) < 32:
            problems.append("JWT_SECRET must be a random secret of at least 32 characters")
        if not self.cookie_secure:
            problems.append("COOKIE_SECURE must be true (HTTPS only)")
        if self.demo_today is not None:
            problems.append("DEMO_TODAY must be unset (it freezes the clock for demos)")
        if any(o.startswith("http://") for o in self.cors_origins):
            problems.append("CORS_ORIGINS must list https:// origins only")
        if "merchantpay:merchantpay@" in self.database_url:
            problems.append("DATABASE_URL must not use the development credentials")
        if problems:
            raise ValueError("Unsafe production configuration: " + "; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
