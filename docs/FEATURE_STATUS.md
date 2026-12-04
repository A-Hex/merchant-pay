# Feature status

Verified against the source code and tests on 2026-12-04. **Implemented** means it works end to end
(API, UI, tests). **Partial** means it works but has a stated limit. **Missing** means it does not
exist. **External** means it depends on approvals or partners that do not exist today.

CEO-Pay is **financial-analytics software**. It does not process, acquire, hold or move funds.

## Product capabilities

| Area | Status | Where | Notes |
|---|---|---|---|
| Public website (home, product, features, how it works, security, FAQ, contact) | Implemented | `features/site/HomePage.tsx` | FR/AR, RTL. No figures, logos, testimonials or partnerships. |
| Request-a-demo form | Implemented | `POST /public/demo-requests`, `contexts/public` | Stored in `demo_requests`. Validation, honeypot, 5/hour/IP. Read with `python -m app.ops.admin demo-requests`. No e-mail notification. |
| Legal notice, privacy, terms | Partial | `features/site/LegalPage.tsx` | Drafts marked for legal review. Publisher identity comes from `VITE_LEGAL_*`, and nothing is invented. |
| Sign-in, sign-out, session expiry | Implemented | `contexts/identity` | Argon2, httpOnly SameSite=Lax JWT cookie (8 h), throttling, login history. |
| Password recovery | Partial | `app/ops/admin.py set-password` | Done by an administrator. Self-service reset needs an e-mail service (not configured). The sign-in page says so. |
| Merchant onboarding | Partial | `app/ops/admin.py create-merchant / create-user` | Administrator CLI. There is no self-service sign-up and no web admin console. |
| Dashboard (KPIs, trend, channels, statuses, activity, Merchant Pulse) | Implemented | `features/dashboard` | Every figure comes from `/analytics/*` and `/insights/pulse`. Drill-down links to the ledger. |
| Transaction ledger (search, status/channel/date filters, pagination, detail, provenance) | Implemented | `features/transactions` | Filters live in the URL. No amount-range filter. |
| Transaction export | Partial | Reports CSV/PDF | Aggregated reports only, by design. There is no row-level ledger export. |
| **Transaction file import** | Implemented (new) | `features/imports`, `/imports*` | CSV/XLSX, preview, column mapping, row errors, idempotent re-upload, all-or-nothing, history, audit. |
| Collections (status-separated, period A vs B) | Implemented | `features/collections` | Statuses in the source schema: accepted, declined, cancelled, refunded. The schema has no capture, settlement or net-settled fields, so the app does not invent them. |
| Alerts (4 rules, evidence, acknowledge/resolve, dedupe) | Implemented | `features/alerts` | Evaluation is on demand (button, or after a seed), not scheduled. |
| Growth simulator + Scenario Lab | Implemented | `features/simulator` | Assumptions shown and editable. Labelled as scenarios, not forecasts. |
| Insights: decline radar (Beta-Binomial) | Implemented (labelled beta in marketing) | `features/insights` | Prior, window, minimum sample and uncertainty are displayed. It never claims fraud. |
| Customers / win-back (RFM) | Partial | `features/customers` | Needs a pseudonymous `customer_token`, which only the synthetic fixture has. Otherwise the page says "unavailable". |
| Loyalty studio | Partial | `features/loyalty` | Hypothetical programme on synthetic data. Pilot points ledger only. |
| Reports (PDF/CSV, aggregated) | Implemented | Profile → Reports | Marked "synthetic" when any data in the period is synthetic. |
| Merchant profile (view, owner-only edit, audited) | Implemented | `features/merchant` | |
| French / Arabic, RTL | Implemented | `i18n/*.json` | 801 keys in both files, parity checked. Import row messages from the API are translated by pattern; unknown messages show in English. |
| Light / dark theme | Implemented | `components/theme.tsx` | |
| Responsive layout | Implemented | | Checked at 390 px and 1440 px (FR and AR). |

## Depends on external approvals or partners (not implemented, not claimed)

| Capability | What it would need |
|---|---|
| Live feed from SATIM, banks or acquirers | An authorised partner, official API access and a regulatory classification of the product. Today data arrives **only** by file import. |
| Any payment processing, acquiring, custody or payouts | Out of scope. It would require licensing as a payment service. |
| Settlement / net-settled amounts | Settlement files from an acquirer or bank. The current schema has none. |
| Personal-data formalities (Algerian Law 18-07) | Publisher declarations/authorisations and legal review before real merchant data is used. |
| Security certification | An independent penetration test and audit. None has been done or is claimed. |

## Data

All bundled data is **synthetic** (`data_origin = synthetic_demo`): merchants `M-DEMO-01` and
`M-DEMO-02`. The UI, reports and provenance badges label it. The demo clock is frozen at 2026-11-20
(`DEMO_TODAY` / `VITE_DEMO_TODAY`).
