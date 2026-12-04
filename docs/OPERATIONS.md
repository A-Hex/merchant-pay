# Deployment and operations guide

This guide is a starting point. Before any real merchant data is processed, have the deployment
reviewed by someone who will run it, and complete the legal steps in `FEATURE_STATUS.md`.

## 1. Architecture in production

```
browser ──HTTPS──> reverse proxy (TLS, e.g. nginx/Caddy)
                    ├── /            static files: src/frontend/dist (npm run build)
                    └── /api, /health  FastAPI (uvicorn) ──> PostgreSQL 16
```

Serve the frontend and the API on **the same origin**. The session cookie is SameSite=Lax and the
API refuses cross-origin writes.

## 2. Required configuration (backend)

| Variable | Production value |
|---|---|
| `APP_ENV` | `production`: turns unsafe settings into a startup error |
| `JWT_SECRET` | Random, ≥ 32 characters (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `COOKIE_SECURE` | `true` |
| `DATABASE_URL` | Dedicated user and strong password (not `merchantpay:merchantpay`) |
| `CORS_ORIGINS` | `["https://your-domain"]`, https only |
| `DEMO_TODAY` | **unset** |
| `EXPOSE_API_DOCS` | leave unset (Swagger is off in production) or `false` |
| `TIMEZONE` | `Africa/Algiers` |

In production, the API **refuses to start** if `JWT_SECRET` is a default or shorter than 32
characters, `COOKIE_SECURE` is false, `DEMO_TODAY` is set, an `http://` origin is allowed or the
development database credentials are used (`app/config.py`, tested in
`tests/integration/test_public_and_config.py`).

Frontend build variables (`src/frontend/.env.example`): set `VITE_CONTACT_EMAIL`,
`VITE_LEGAL_ENTITY`, `VITE_LEGAL_ADDRESS` and `VITE_LEGAL_REGISTRATION`. **Do not** set
`VITE_DEMO_MODE` or `VITE_DEMO_TODAY`.

## 3. Deploy

```bash
# backend image (runs `alembic upgrade head` on start, then uvicorn)
docker build -t ceo-pay-api src/backend
docker run -d --env-file /secure/ceo-pay.env -p 127.0.0.1:8000:8000 ceo-pay-api

# frontend
cd src/frontend && npm ci && npm run build   # -> dist/, served by the reverse proxy
```

Run uvicorn behind the proxy with `--proxy-headers --forwarded-allow-ips=<proxy IP>`, so that login
throttling and login history see the real client IP. Without these flags every user shares the
proxy's IP, and 20 failed logins from anyone lock everyone out for 15 minutes.

The provided `docker-compose.yml` is a **development** setup. It has dev credentials, exposes
Postgres on 5433 and freezes the demo clock. Do not use it as is in production.

## 4. Database

- Migrations: `alembic upgrade head`. This runs automatically when the API container starts. All
  migrations so far are additive.
- **Never run `make seed` / `python -m app.seed.reset` against real data.** It deletes every row.
  With `APP_ENV=production` it refuses to run unless explicitly forced.
- Backups: schedule `pg_dump -Fc` (for example daily, kept 30 days) to storage outside the
  database host, and test a restore regularly. No backup is configured by this repository.

## 5. Accounts (administrator CLI)

No web admin console exists. Use the CLI inside the API container (`docker compose exec backend …`)
or locally:

```bash
python -m app.ops.admin create-merchant --id M-0001 --name "Épicerie Exemple" --category Épicerie
python -m app.ops.admin create-user --email owner@example.dz --merchant-id M-0001 --role owner
python -m app.ops.admin set-password --email owner@example.dz      # password reset (≥ 12 chars)
python -m app.ops.admin demo-requests [--all] [--mark-handled]    # website contact requests
```

Passwords are typed without echo (or piped with `--password-stdin`) and never passed as arguments.
Do not create the `@ceo-pay.test` demo accounts in production.

## 6. Monitoring and logs

- `GET /health` returns `{"status": "ok"}` and is used for liveness.
- Logs: `merchant_pay.auth` (throttled logins), `merchant_pay.security` (refused cross-origin
  requests), `merchant_pay.public` (demo requests, no personal data).
- Audit trail: the `audit_events` table records logins, profile edits, imports and report exports.
  It stores no amounts.

## 7. Known operational limits

- The login throttle and demo-request limiter are **in-memory** (single process). With several
  API replicas, move them to a shared store such as Redis.
- Alerts are evaluated on demand. A scheduled evaluation job does not exist yet.
- Uploads are capped at 5 MB / 50,000 rows per file and processed synchronously.
