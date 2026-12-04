"""Public (unauthenticated) website endpoints: the request-a-demo form.

Stored in demo_requests for the team to follow up (`python -m app.ops.admin demo-requests`,
docs/OPERATIONS.md). Defences: strict field validation, a hidden honeypot field, a per-IP limit
(in-memory, like the login throttle) and the global Origin check on POST. Nothing is e-mailed
automatically and nothing is echoed back.
"""

import logging
import re
import threading
import time
from collections import deque
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.container import get_db
from app.db.models import DemoRequestRow
from app.shared.domain.errors import TooManyAttempts

router = APIRouter(prefix="/public", tags=["public"])
log = logging.getLogger("merchant_pay.public")
_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,189}\.[A-Za-z]{2,24}$")
_PHONE = re.compile(r"^[0-9+()./\s-]{6,40}$")


class DemoRequestLimiter:
    def __init__(self, max_per_window: int = 5, window_seconds: int = 3600) -> None:
        self._max, self._window = max_per_window, window_seconds
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, ip: str) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._hits) > 10_000:
                self._hits = {k: q for k, q in self._hits.items() if q and q[-1] > now - self._window}
            q = self._hits.setdefault(ip, deque())
            while q and q[0] <= now - self._window:
                q.popleft()
            if len(q) >= self._max:
                raise TooManyAttempts(int(q[0] + self._window - now) + 1)
            q.append(now)


def get_demo_limiter(request: Request) -> DemoRequestLimiter:
    return request.app.state.demo_request_limiter


class DemoRequestIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    organization: str = Field(min_length=2, max_length=160)
    email: str = Field(min_length=5, max_length=254)
    phone: str | None = Field(default=None, max_length=40)
    message: str = Field(default="", max_length=2000)
    locale: Literal["fr", "ar"] = "fr"
    consent: bool
    website: str = Field(default="", max_length=200)  # honeypot: humans never see or fill it

    @field_validator("name", "organization", "message")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip().lower()
        if not _EMAIL.match(v):
            raise ValueError("invalid e-mail address")
        return v

    @field_validator("phone")
    @classmethod
    def _phone(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        if not _PHONE.match(v.strip()):
            raise ValueError("invalid phone number")
        return v.strip()

    @field_validator("consent")
    @classmethod
    def _consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError("consent is required to be contacted")
        return v


class DemoRequestAck(BaseModel):
    status: Literal["received"]


@router.post("/demo-requests", status_code=status.HTTP_202_ACCEPTED, response_model=DemoRequestAck)
def create_demo_request(body: DemoRequestIn, request: Request, db: Session = Depends(get_db),
                        limiter: DemoRequestLimiter = Depends(get_demo_limiter)) -> DemoRequestAck:
    limiter.check(request.client.host if request.client else "unknown")
    if body.website:  # bot: answer exactly like a success, store nothing
        log.info("demo request honeypot triggered")
        return DemoRequestAck(status="received")
    db.add(DemoRequestRow(name=body.name, organization=body.organization, email=body.email,
                          phone=body.phone, message=body.message, locale=body.locale,
                          created_at=datetime.now(UTC)))
    log.info("demo request stored")  # no personal data in logs
    return DemoRequestAck(status="received")
