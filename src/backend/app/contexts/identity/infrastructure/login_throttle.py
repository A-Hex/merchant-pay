"""In-memory sliding-window throttle for failed logins (single API process, hackathon scale).

Two limits, both counting FAILED attempts only:
- per (email, client IP): slows password guessing against one account;
- per client IP: slows spraying one password across many accounts.
A successful login clears the (email, IP) counter. State lives in the process: it resets on
restart and is not shared between replicas (a shared store such as Redis would be the next step).
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import NamedTuple

MAX_TRACKED_KEYS = 10_000


class Attempt(NamedTuple):
    retry_after: int | None  # seconds to wait; None means this attempt was let through and reserved
    started: float  # the clock value recorded as this attempt's reservation


class LoginThrottle:
    def __init__(self, max_per_account: int = 5, max_per_ip: int = 20, window_seconds: int = 900,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._limits = {"acct": max_per_account, "ip": max_per_ip}
        self._window = window_seconds
        self._clock = clock
        self._failures: dict[str, deque[float]] = {}
        self._refusal_logged_until: dict[str, float] = {}  # acct key -> end of the logged lockout
        self._lock = threading.Lock()

    @staticmethod
    def _keys(email: str, ip: str) -> dict[str, str]:
        return {"acct": f"acct:{email.strip().lower()}|{ip}", "ip": f"ip:{ip}"}

    def _recent(self, key: str, now: float) -> deque[float]:
        q = self._failures.get(key)
        if q is None:
            return deque()
        while q and q[0] <= now - self._window:
            q.popleft()
        if not q:
            del self._failures[key]
        return q

    def retry_after(self, email: str, ip: str) -> int | None:
        """Seconds until the next attempt is allowed, or None if allowed now."""
        now = self._clock()
        with self._lock:
            waits = []
            for kind, key in self._keys(email, ip).items():
                q = self._recent(key, now)
                if len(q) >= self._limits[kind]:
                    waits.append(q[0] + self._window - now)
            return max(1, math.ceil(max(waits))) if waits else None

    def acquire(self, email: str, ip: str) -> Attempt:
        """Check the limits and, if allowed, count this attempt as a failure in the SAME locked step.

        Checking and recording separately let a burst of concurrent requests all pass the check
        while the slow password hash ran. The reservation is undone by `succeeded` or `abandoned`.
        """
        now = self._clock()
        with self._lock:
            keys = self._keys(email, ip)
            waits = []
            for kind, key in keys.items():
                q = self._recent(key, now)
                if len(q) >= self._limits[kind]:
                    waits.append(q[0] + self._window - now)
            if waits:
                return Attempt(max(1, math.ceil(max(waits))), now)
            self._bound(now)
            for key in keys.values():
                self._failures.setdefault(key, deque()).append(now)
            return Attempt(None, now)

    def succeeded(self, email: str, ip: str, attempt: Attempt) -> None:
        """Correct password: clear the account counter and give back the IP slot this attempt held."""
        with self._lock:
            keys = self._keys(email, ip)
            self._failures.pop(keys["acct"], None)
            self._unreserve(keys["ip"], attempt.started)

    def abandoned(self, email: str, ip: str, attempt: Attempt) -> None:
        """The attempt failed for a reason other than credentials (e.g. a DB error): do not count it."""
        with self._lock:
            for key in self._keys(email, ip).values():
                self._unreserve(key, attempt.started)

    def _unreserve(self, key: str, stamp: float) -> None:
        q = self._failures.get(key)
        if q is None:
            return
        try:
            q.remove(stamp)
        except ValueError:
            return
        if not q:
            del self._failures[key]

    def _bound(self, now: float) -> None:
        if len(self._failures) >= MAX_TRACKED_KEYS:  # bound memory: drop expired entries
            for key in list(self._failures):
                self._recent(key, now)

    def first_refusal(self, email: str, ip: str, wait: int) -> bool:
        """True once per lockout of this (email, IP): callers log one THROTTLED event, not one per retry,
        so a client hammering a locked account cannot flood the owner's login history."""
        now = self._clock()
        key = self._keys(email, ip)["acct"]
        with self._lock:
            if self._refusal_logged_until.get(key, 0.0) > now:
                return False
            if len(self._refusal_logged_until) >= MAX_TRACKED_KEYS:
                self._refusal_logged_until = {k: v for k, v in self._refusal_logged_until.items() if v > now}
            self._refusal_logged_until[key] = now + wait
            return True

    def record_failure(self, email: str, ip: str) -> None:
        now = self._clock()
        with self._lock:
            self._bound(now)
            for key in self._keys(email, ip).values():
                self._failures.setdefault(key, deque()).append(now)

    def reset(self, email: str, ip: str) -> None:
        with self._lock:
            self._failures.pop(self._keys(email, ip)["acct"], None)
