# User guide

## For merchants

**Sign in.** Open the site, choose *Se connecter*, then enter the e-mail and password your
administrator gave you. After 5 failed attempts the account is paused for 15 minutes. If you forgot
your password, ask your administrator to set a new one; self-service reset is not available yet.

**Language and theme.** Use the *العربية / Français* switch (top right, or the user menu). Arabic
uses a full right-to-left layout. The theme button switches between light, dark and system.

**Period.** The period picker in the header (7, 30, 90 days or custom dates) applies to the
dashboard, collections, insights and the ledger.

| Page | What it is for |
|---|---|
| Tableau de bord | Accepted collections, acceptance rate, average basket, trend, channel and status mix, Merchant Pulse summary. Click a status to open the matching transactions. |
| Transactions | Search by ID, filter by status, channel and dates, then open a transaction to see its source batch. |
| Encaissements | Accepted, declined, cancelled and refunded amounts kept separate, with period A vs B comparison. *Accepted* means authorised by the payment network. It does **not** prove that money has reached your bank account. |
| Alertes | Drops in collections, decline spikes, inactivity and goal reached. Each alert shows its numbers and a link to the evidence. Click *Relancer l'analyse* to recompute alerts after an import. Any user of the merchant (owner or staff) can acknowledge or resolve an alert. |
| Imports | Add transactions from a CSV or Excel export (see below). |
| Analyses | Decline-rate radar per channel, with uncertainty. A signal is a statistical difference to investigate. It is not proof of fraud. |
| Simulateur | Growth scenarios with visible assumptions. These are projections, not guarantees. |
| Clients / Fidélité | Only available when transactions carry a pseudonymous customer token (the demo data has synthetic tokens). |
| Profil | Business name, category, opening days, monthly goal (owner only), reports (PDF/CSV) and your login history. |

### Importing transactions

1. Download the CSV template from the *Imports* page, or use your own export.
2. Required columns: transaction ID, date and time (shop local time), amount in DZD, channel and
   status. French or English headers are recognised. If a column is not recognised, map it
   manually in *Correspondance des colonnes*.
3. Drop the file. CEO-Pay reads and checks **every row** before saving anything. It shows rows read,
   new rows, rows already present and rows with errors, with the reason for each error.
4. If any row has an error, **nothing is imported**. Fix the file and drop it again.
5. Click *Importer N transactions*. Re-uploading the same export is harmless: rows that are already
   present with identical values are skipped. A row with an existing ID but different values blocks
   the import, so history is never overwritten.
6. Open *Alertes* and click *Relancer l'analyse* so alerts include the new data.

Only the account **owner** can import. Staff can check a file and view the history. Card numbers,
CVV and PIN are never accepted.

## For administrators

Accounts are managed with the command-line tool described in `OPERATIONS.md §5`:

- **create a merchant:** `create-merchant`
- **give someone access:** `create-user --role owner|staff`
- **reset a password:** `set-password`
- **read website demo requests:** `demo-requests`

Roles: **owner** can edit the profile, import transactions, save loyalty programmes and run the
loyalty pilot. **Staff** can read everything for the merchant, check import files, acknowledge or resolve
alerts and record win-back decisions.

For the demo environment (synthetic data, frozen date), see `demo_runbook.md`.
