# Sample import files (synthetic)

Invented rows for demonstrating the **Imports** page. They are not real transactions.

- `demo_import_septembre.csv`: 6 valid rows dated September 2026, deliberately outside the
  windows the demo script quotes (Oct 22 – Nov 20). Importing it into `M-DEMO-01` does not change
  the figures in `docs/demo_runbook.md`. Importing it a second time shows the idempotency
  ("6 déjà présentes", nothing imported).
- `demo_import_erreurs.csv`: 4 invalid rows (bad amount, ambiguous thousands separator,
  impossible date, unknown channel) that show row-level validation. Nothing is imported.
