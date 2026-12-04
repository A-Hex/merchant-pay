# Demo runbook (6 official steps)

## Setup

**First install (empty machine).** This creates the synthetic demo data:
```bash
make install
make up seed                                           # Postgres + API, then WIPES and reseeds demo data
cp src/frontend/.env.example src/frontend/.env.local   # then set VITE_DEMO_MODE=true on the demo laptop
make dev-front                                         # http://localhost:5173
```

**Existing install (keep current data).** Do **not** run `make seed` again. Rebuild the API so
the container runs the latest code and applies the additive migrations on start:
```bash
docker compose up -d --build backend      # runs `alembic upgrade head`, keeps every row
make dev-front                            # or, for https://localhost:5173: make certs (once) && make dev-front-https
```

Then, before the audience arrives:
- Open http://localhost:5173. Signed out, the root shows the public website.
- Sign in once as the demo merchant to warm the caches. The credentials are in `README.md §1`;
  with `VITE_DEMO_MODE=true` the sign-in page shows them.
- Keep `data/samples/demo_import_septembre.csv` and `demo_import_erreurs.csv` within reach (step 2b).
- Keep screenshots or a screen recording of the happy path in case connectivity fails.
- If you lock yourself out (5 failed logins), `docker compose restart backend` clears the throttle.
- Only as a last resort, and only on a demo database: `make seed` (about 5 s) restores the known state.
  It deletes every row, including imports.

The demo clock is frozen at **2026-11-20** (`DEMO_TODAY` / `VITE_DEMO_TODAY`). Say so: the data
is synthetic and ends on that date.

## Script
| # | Do live | Point out |
|---|---|---|
| 0 (30 s) | Public site `/welcome`: hero, *Fonctionnement*, *Sécurité*, FAQ "Êtes-vous connectés à la SATIM ?" | Analytics software, not a payment service. No live SATIM or bank link: data comes from file imports. Switch to العربية to show RTL. |
| 1 | Log in as the demo merchant | The dashboard is scoped to *Épicerie Démo Boumerdès*. Log in as `demo2` to show different data (tenant isolation). |
| 2 | Transactions: search an ID, combine status, channel and dates, open the detail | The detail shows the data origin and import batch (provenance). |
| 2b (45 s) | Imports: drop `demo_import_erreurs.csv`, then `demo_import_septembre.csv` → *Importer 6 transactions*. Drop it again | Row-level errors and nothing imported (all-or-nothing). Then 6 new rows with provenance in the history. The second upload shows "6 déjà présentes": idempotent. The rows are dated September, so the figures below do not change. |
| 3 | Collections: pick the last 14 days and compare with the previous 14 | Accepted vs declined, cancelled and refunded stay separate. The total matches the filtered ledger. |
| 4a | Dashboard, period 7–20 Nov: read the **Merchant Pulse** | −50.9 % (−260,218.78 DZD). Explained by volume (−281,006.14) partly offset by a higher basket (+20,787.36): the parts sum exactly. Goal 32.5 % of 1.5 M DZD, 101,290 DZD/day needed. |
| 4b | Insights, same period | Accepted collection 251,356.50 DZD vs 511,575.28 DZD (−50.9 %). Radar, all channels: **Elevated**, 10/74 vs 6/148, P(higher) = 98.8 %. E-commerce holds 43,256 of 54,905 DZD declined, but with only 17 attempts it is honestly marked **Insufficient data**. That is the sample-size guard working. |
| 4c (optional, 45 s) | Clients → Reconquête | 22 at-risk customers hold 18.1 % of historical tokenised value (1,036,453.66 DZD). The top ones are high-value regulars silent 22–25 days against a 6–8 day rhythm (evidence shown per customer). Log in as `demo2`: "no customer identifier", so nothing is invented. Say it: the tokens are synthetic and planted, and the rule recovers 14/14 planted drifters as at-risk or watch without seeing the labels. |
| 5 | Alerts: open `COLLECTION_DROP`, acknowledge it | A persisted alert with metric, windows, threshold, values and a link to the evidence. |
| 6 | Simulator: +15% volume | Projected count and collection, the delta, and the assumptions panel. Then scroll to the **Scenario Lab** (30-day baseline 22 Oct–20 Nov, 837,298.37 DZD): Base +15 % = +125,594.76 DZD exactly; Ambitious +340,504.89 DZD, with the bridge showing volume +251,189.51, moving 20 % of e-commerce to POS +9,641.93, acceptance +23,587.58 (bank transfer capped: no declines to recover), ticket +56,085.87. Reaching the 1.5 M DZD monthly goal needs +79.15 % volume. |
| 6b (optional, Q&A) | Fidélité: margin 25 %, fixed cost 20,000 DZD, defaults otherwise → Calculate | 1 % back on 2.68 M DZD of identified sales. Base scenario (+3 %, 50 % redemption): **−13,494.99 DZD**, because 97 % of the reward cost rewards sales the merchant already had. Break-even needs **+5.1 %** sales (≈ 35 extra transactions). Save → Run pilot twice: 26,421 points, the second run adds 0 (idempotent). |

## Likely questions
See blueprint §16: why no deep learning, refund treatment, and whether the data is real (it is synthetic).
