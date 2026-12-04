from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from app.contexts.identity.application.ports import (
    AccessRepository,
    AuditLog,
    LoginHistoryRepository,
    MerchantRepository,
    PasswordHasher,
    TokenService,
    UserRepository,
)
from app.contexts.identity.domain.model import LoginEvent, LoginOutcome, Merchant, MerchantAccess, Role, User
from app.shared.domain.errors import DomainError, Forbidden, InvalidCredentials, NotFound
from app.shared.domain.merchant_scope import MerchantScope
from app.shared.domain.money import Money


class Authenticate:
    def __init__(self, users: UserRepository, hasher: PasswordHasher, tokens: TokenService,
                 audit: AuditLog | None = None) -> None:
        self._users, self._hasher, self._tokens, self._audit = users, hasher, tokens, audit

    def execute(self, email: str, password: str) -> str:
        user = self._users.get_by_email(email.strip().lower())
        if user is None or not user.is_active or not self._hasher.verify(password, user.password_hash):
            raise InvalidCredentials()  # same error whatever failed: no account enumeration
        if self._audit is not None:
            self._audit.record(user.id, "auth.login", f"user:{user.id}")
        return self._tokens.issue(user.id)


class ResolveScope:
    """The ONLY producer of MerchantScope. Server-side mapping is the authority."""

    def __init__(self, access: AccessRepository) -> None:
        self._access = access

    def execute(self, user_id: int, requested_merchant_id: str | None = None) -> MerchantScope:
        grants = self._access.for_user(user_id)
        if not grants:
            raise Forbidden("No merchant assigned to this user")
        if requested_merchant_id is None:
            grant = grants[0]
        else:
            grant = next((g for g in grants if g.merchant_id == requested_merchant_id), None)
            if grant is None:
                raise Forbidden("Merchant not accessible")
        return MerchantScope(user_id=user_id, merchant_id=grant.merchant_id, role=grant.role.value)


@dataclass(frozen=True, slots=True)
class Me:
    user: User
    merchant: Merchant
    accessible: list[MerchantAccess]


class GetMe:
    def __init__(self, users: UserRepository, access: AccessRepository,
                 merchants: MerchantRepository) -> None:
        self._users, self._access, self._merchants = users, access, merchants

    def execute(self, scope: MerchantScope) -> Me:
        user = self._users.get(scope.user_id)
        merchant = self._merchants.get(scope.merchant_id)
        if user is None or merchant is None:
            raise NotFound("Profile not found")
        return Me(user, merchant, self._access.for_user(scope.user_id))


WEEKDAYS = ("sun", "mon", "tue", "wed", "thu", "fri", "sat")


@dataclass(frozen=True, slots=True)
class ProfileChanges:
    """Only the fields the merchant actually sent; None means "leave unchanged"."""

    display_name: str | None = None
    category: str | None = None
    operating_days: tuple[str, ...] | None = None
    monthly_goal: Money | None = None
    clear_monthly_goal: bool = False


class UpdateMerchantProfile:
    """Owner-only profile edit. Writes an audit event naming the changed fields (not their values)."""

    def __init__(self, merchants: MerchantRepository, audit: AuditLog) -> None:
        self._merchants, self._audit = merchants, audit

    def execute(self, scope: MerchantScope, changes: ProfileChanges) -> Merchant:
        if scope.role != Role.OWNER.value:
            raise Forbidden("Only the merchant owner can edit the profile")
        merchant = self._merchants.get(scope.merchant_id)
        if merchant is None:
            raise NotFound("Merchant not found")

        updates: dict[str, object] = {}
        if changes.display_name is not None:
            name = changes.display_name.strip()
            if not name:
                raise DomainError("Display name cannot be empty")
            updates["display_name"] = name
        if changes.category is not None:
            updates["category"] = changes.category.strip()
        if changes.operating_days is not None:
            unknown = set(changes.operating_days) - set(WEEKDAYS)
            if unknown or not changes.operating_days:
                raise DomainError("Operating days must be a non-empty subset of sun..sat")
            updates["operating_days"] = tuple(d for d in WEEKDAYS if d in changes.operating_days)
        if changes.clear_monthly_goal:
            updates["monthly_goal"] = None
        elif changes.monthly_goal is not None:
            if changes.monthly_goal.centimes <= 0:
                raise DomainError("Monthly goal must be positive")
            updates["monthly_goal"] = changes.monthly_goal

        if not updates:
            return merchant
        updated = replace(merchant, **updates)
        self._merchants.save(updated)
        self._audit.record(scope.user_id, "merchant.profile_updated",
                           f"merchant:{merchant.merchant_id} fields:{','.join(sorted(updates))}")
        return updated


# ---- login history -----------------------------------------------------------------------------
class RecordLoginEvent:
    """Store an authentication event for an EXISTING account only.

    Attempts on unknown e-mails are not stored: the history must not become a list of probed
    addresses, and storing them would not help the account owner.
    """

    def __init__(self, users: UserRepository, history: LoginHistoryRepository) -> None:
        self._users, self._history = users, history

    def for_email(self, email: str, outcome: LoginOutcome, ip: str, user_agent: str, now: datetime) -> bool:
        user = self._users.get_by_email(email.strip().lower())
        if user is None:
            return False
        self.for_user(user.id, outcome, ip, user_agent, now)
        return True

    def for_user(self, user_id: int, outcome: LoginOutcome, ip: str, user_agent: str, now: datetime) -> None:
        self._history.record(LoginEvent(user_id, outcome, now, ip[:64], user_agent[:300]))


@dataclass(frozen=True, slots=True)
class LoginHistory:
    events: list[LoginEvent]
    failures_last_30_days: int
    previous_success: datetime | None  # newest sign-in OTHER than the current session's, to spot a stranger


# The SUCCESS event is stamped just before the token is issued, and JWT `iat` is whole seconds.
SESSION_MATCH_TOLERANCE = timedelta(seconds=2)


class GetLoginHistory:
    def __init__(self, history: LoginHistoryRepository) -> None:
        self._history = history

    def execute(self, user_id: int, now: datetime, limit: int = 20,
                session_started: datetime | None = None) -> LoginHistory:
        window = self._history.recent(user_id, 500)  # retention keeps this small (90 days)
        since = now - timedelta(days=30)
        successes = [e for e in window if e.outcome is LoginOutcome.SUCCESS]  # newest first
        return LoginHistory(
            events=window[:limit],
            failures_last_30_days=sum(1 for e in window if e.occurred_at >= since
                                      and e.outcome in (LoginOutcome.FAILURE, LoginOutcome.THROTTLED)),
            previous_success=_previous_success(successes, session_started),
        )


def _previous_success(successes: list[LoginEvent], session_started: datetime | None) -> datetime | None:
    """The newest sign-in that is not the one that started the current session.

    Assuming the newest success IS the current session would hide a sign-in made by someone else
    after this session began: that later sign-in is exactly what the owner needs to see.
    """
    if session_started is None:  # unknown session start: fall back to "the one before the newest"
        return successes[1].occurred_at if len(successes) > 1 else None
    own = next((e for e in successes if e.occurred_at <= session_started + SESSION_MATCH_TOLERANCE), None)
    others = [e for e in successes if e is not own]
    return others[0].occurred_at if others else None
