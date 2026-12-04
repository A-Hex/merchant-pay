# Security review and remaining risks

This is a code-level engineering review (2026-12-04), **not** a penetration test, certification or
legal assessment. Each item below cites where it is implemented or tested.

## Controls verified in code

| Control | Implementation | Test |
|---|---|---|
| Password hashing | Argon2 (`identity/infrastructure/security.py`) | `test_auth_security.py` |
| Session | JWT in an httpOnly, SameSite=Lax cookie. `Secure` via `COOKIE_SECURE`. TTL 8 h | `test_api.py`, `test_auth_security.py` |
| CSRF | SameSite=Lax + Origin check on every POST/PUT/PATCH/DELETE (`shared/api/security.py`). File uploads use a non-safelisted content type, so cross-site pages need a preflight, which CORS refuses | `test_auth_security.py`, `test_imports_api.py::test_cross_site_upload_is_refused` |
| Login throttling | 5 failures per e-mail+IP and 20 per IP in 15 min. The limit is checked and reserved atomically, so concurrent bursts cannot exceed it | `test_login_throttle.py` (incl. 40-thread burst) |
| Login history | Per-user, 90-day retention, one THROTTLED event per lockout. "Previous sign-in" is matched to the current session token | `test_login_history*.py` |
| Tenant isolation | Scope resolved server-side (`container.get_scope`). Another merchant's record returns 404. Imports force the signed-in merchant and refuse foreign IDs without revealing the owner | `test_api.py`, `test_imports_api.py` |
| Authorization | Owner-only: profile edit, import, loyalty programme and pilot. Read access for any role on the merchant | `test_profile_api.py`, `test_imports_api.py::test_import_requires_auth_and_owner` |
| Upload safety | 5 MB / 50k rows; extension and magic bytes checked; zip-bomb guard; macros refused; formulas never evaluated; no partial writes; DB constraint race → 409 | `test_imports_api.py` |
| Input validation | Pydantic models; amounts parsed with `Decimal` into integer centimes; ambiguous separators and >2 decimals refused on upload; card-like tokens refused | `test_import.py`, `test_imports_api.py` |
| SQL injection | SQLAlchemy expressions only; no string-built SQL | review |
| Error handling | Domain errors map to generic messages; stack traces are never returned | `shared/api/errors.py` |
| Security headers | nosniff, DENY framing, referrer policy, permissions policy, COOP, CSP on JSON responses | `test_auth_security.py` |
| Audit log | Logins, profile edits, imports, report exports. No amounts | `test_profile_api.py`, `test_imports_api.py` |
| Production config | `APP_ENV=production` refuses default/short secret, insecure cookies, demo clock, http CORS and dev DB credentials. Swagger is off by default | `test_public_and_config.py` |
| Destructive seed | `app.seed.reset` refuses to run in production unless explicitly forced | review |
| Public form | Validation, honeypot, 5/hour/IP limit, no personal data in logs | `test_public_and_config.py` |
| Demo credentials | The sign-in page shows them only when `VITE_DEMO_MODE=true` | review |

## Fixed during this review

- Concurrent logins could bypass the throttle (check-then-record race).
- "Previous sign-in" could hide a login by someone else.
- Throttled retries could flood a user's login history.
- A report could label synthetic data as real when the current period was empty.
- A buyer with two purchases on one day was counted as ACTIVE.
- The Origin check rejected same-site requests when a default port (`:443`/`:80`) was written on only one side.
- The loyalty break-even uplift could round to a value that does not cover costs.
- Pilot accrual read the whole transaction history instead of starting at the programme start date.
- The demo password was always shown on the sign-in page.
- No production guard existed for secrets, cookies or API docs.

## Remaining risks (prioritised)

| # | Risk | Severity | Recommendation |
|---|---|---|---|
| 1 | No independent penetration test. Dependency audit not completed: `npm audit` and `pip-audit` were attempted on 2026-12-04 but their registries timed out from the build machine | High before production | Run `npm audit --omit=dev` and `uvx pip-audit` from a connected machine, plus an external pentest, before real data |
| 2 | Throttles are in-memory (reset on restart, not shared across replicas) | Medium | Move to Redis. Run a single replica until then |
| 3 | Behind a proxy without `--proxy-headers`, all users share one IP bucket (20 failures lock everyone out) | Medium | Configure trusted proxy headers (`OPERATIONS.md §3`) |
| 4 | No self-service password reset, MFA or session revocation (a JWT stays valid until it expires) | Medium | Add an e-mail reset flow, optional TOTP and a token denylist or session table |
| 5 | Any role on a merchant can acknowledge/resolve alerts and record win-back decisions | Low (product decision) | Decide whether staff may do this. If not, add owner checks |
| 6 | Login history keeps only the newest 500 events for totals | Low | Compute counts with SQL aggregates |
| 7 | No backups are configured by the repository | High for production | Scheduled `pg_dump` with restore tests |
| 8 | Legal: personal-data formalities (Law 18-07), legal notice and terms are drafts | High for production | Legal review. Fill in the `VITE_LEGAL_*` values |
| 9 | Regulatory classification of the product (analytics vs payment service) is not formally confirmed | High before partnerships | Obtain a formal opinion. Do not connect to payment flows without it |
| 10 | `generated_at` on reports is timezone-naive | Low | Keep it timezone-aware |
