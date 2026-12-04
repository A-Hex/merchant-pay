"""Public demo-request form and production configuration guards."""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.db.models import DemoRequestRow

URL = "/api/v1/public/demo-requests"
OK = {"name": "Amina B.", "organization": "Épicerie Test", "email": "Amina@Example.dz",
      "message": "Bonjour", "locale": "fr", "consent": True}


def test_demo_request_is_stored_without_auth(client, seeded):
    r = client.post(URL, json=OK)
    assert r.status_code == 202 and r.json() == {"status": "received"}
    with Session(seeded) as s:
        row = s.scalar(select(DemoRequestRow))
        assert row.email == "amina@example.dz" and row.status == "new"


def test_demo_request_validation_honeypot_and_limit(client, seeded):
    assert client.post(URL, json={**OK, "email": "nope"}).status_code == 422
    assert client.post(URL, json={**OK, "consent": False}).status_code == 422
    assert client.post(URL, json={**OK, "website": "http://spam"}).status_code == 202
    with Session(seeded) as s:
        assert s.scalar(select(DemoRequestRow)) is None  # the bot's request was not stored
    codes = [client.post(URL, json=OK).status_code for _ in range(5)]
    assert codes[-1] == 429 and codes.count(202) == 4  # 5 per IP per hour; the honeypot hit counts


@pytest.mark.parametrize("override, message", [
    ({}, "JWT_SECRET"),
    ({"jwt_secret": "x" * 40}, "COOKIE_SECURE"),
    ({"jwt_secret": "x" * 40, "cookie_secure": True, "demo_today": "2026-11-20"}, "DEMO_TODAY"),
])
def test_production_refuses_unsafe_defaults(override, message):
    with pytest.raises(ValueError, match=message):
        Settings(app_env="production", _env_file=None, **override)


def test_production_with_safe_settings_hides_api_docs():
    s = Settings(app_env="production", _env_file=None, jwt_secret="x" * 40, cookie_secure=True,
                 cors_origins=["https://app.example.dz"],
                 database_url="postgresql+psycopg://app:strong@db:5432/app")
    assert s.is_production and not s.api_docs_enabled
    assert Settings(_env_file=None).api_docs_enabled
