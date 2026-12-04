from datetime import datetime
from typing import Protocol

from app.contexts.identity.domain.model import LoginEvent, Merchant, MerchantAccess, User


class UserRepository(Protocol):
    def get_by_email(self, email: str) -> User | None: ...

    def get(self, user_id: int) -> User | None: ...


class AccessRepository(Protocol):
    def for_user(self, user_id: int) -> list[MerchantAccess]: ...


class MerchantRepository(Protocol):
    def get(self, merchant_id: str) -> Merchant | None: ...

    def save(self, merchant: Merchant) -> None: ...


class AuditLog(Protocol):
    def record(self, actor_id: int, action: str, entity_ref: str) -> None: ...


class PasswordHasher(Protocol):
    def hash(self, password: str) -> str: ...

    def verify(self, password: str, password_hash: str) -> bool: ...


class TokenService(Protocol):
    def issue(self, user_id: int) -> str: ...

    def decode(self, token: str) -> int | None: ...

    def issued_at(self, token: str) -> datetime | None: ...


class LoginHistoryRepository(Protocol):
    def record(self, event: LoginEvent) -> None:
        """Persist immediately, independently of the request's unit of work (a failed login rolls back)."""
        ...

    def recent(self, user_id: int, limit: int) -> list[LoginEvent]: ...
