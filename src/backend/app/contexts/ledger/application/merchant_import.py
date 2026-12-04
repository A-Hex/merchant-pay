"""Merchant-facing transaction import: analyse (preview, no write) and commit (all-or-nothing).

Rules, in order of precedence:
- Scope: every row belongs to the signed-in merchant. A blank merchant_id is filled in; a different
  one is an error. Rows are never written for another merchant, and no merchant is ever created.
- Validation: the same pure parse_row as the seed importer, plus stricter upload checks (ID charset,
  at most 2 decimals, no ambiguous "1,234" thousands separators).
- Duplicates: a transaction ID twice in the file is an error. An ID already stored for this merchant
  with IDENTICAL values is skipped (re-uploading the same export is harmless); with different values
  it is an error (history is never overwritten). An ID stored for another merchant is an error whose
  message does not reveal that merchant.
- Atomicity: any error refuses the whole file. Nothing is written until the file is entirely valid.
"""

from __future__ import annotations

import dataclasses
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Protocol
from uuid import uuid4

from app.contexts.ledger.domain.import_batch import ImportBatch, RowError
from app.contexts.ledger.domain.row_parsing import parse_row
from app.contexts.ledger.domain.transaction import Transaction
from app.shared.domain.enums import DataOrigin
from app.shared.domain.errors import DomainError, Forbidden
from app.shared.domain.merchant_scope import MerchantScope

_ID_RE = re.compile(r"^[A-Za-z0-9._:/-]{1,64}$")
_THOUSANDS_COMMA = re.compile(r"^\d{1,3}(,\d{3})+$")
MAX_REPORTED_ERRORS = 200
SAMPLE_ROWS = 8


@dataclass(frozen=True, slots=True)
class BatchSummary:
    batch_id: str
    source_name: str
    data_origin: DataOrigin
    imported_at: datetime
    rows_for_merchant: int
    skipped_rows: int
    uploaded_by_me: bool
    merchant_upload: bool


class UploadStore(Protocol):
    def existing_by_id(self, ids: Iterable[str]) -> dict[str, Transaction]: ...

    def save_batch(self, batch: ImportBatch, transactions: Sequence[Transaction]) -> None: ...

    def batch_with_hash(self, merchant_id: str, sha256: str) -> ImportBatch | None: ...

    def merchant_category(self, merchant_id: str) -> str | None: ...

    def batches_for(self, scope: MerchantScope) -> list[BatchSummary]: ...


class AuditLog(Protocol):
    def record(self, actor_id: int, action: str, entity_ref: str) -> None: ...


@dataclass
class UploadAnalysis:
    source_name: str
    sha256: str
    total_rows: int
    new_rows: list[Transaction] = field(default_factory=list)
    skipped_rows: int = 0
    errors: list[RowError] = field(default_factory=list)
    previous_batch: ImportBatch | None = None

    @property
    def can_import(self) -> bool:
        return not self.errors and bool(self.new_rows)


@dataclass(frozen=True, slots=True)
class ImportOutcome:
    batch_id: str | None
    imported_rows: int
    skipped_rows: int


def _check_amount_text(value: object) -> str | None:
    """Upload-only strictness. Returns an error message or None."""
    if isinstance(value, float):
        value = repr(value)
    text = str(value).strip().replace(" ", "").replace(" ", "")
    if _THOUSANDS_COMMA.match(text):
        return f"Ambiguous amount '{value}': write it without a thousands separator (e.g. 1234.50)"
    try:
        d = Decimal(text.replace(",", "."))
    except InvalidOperation:
        return None  # parse_row reports "Not a number"
    if d.as_tuple().exponent < -2 and d != d.quantize(Decimal("0.01")):
        return f"Amount '{value}' has more than 2 decimal places"
    return None


def _same(a: Transaction, b: Transaction) -> bool:
    return (a.merchant_id, a.occurred_at, a.amount, a.channel, a.status) == \
           (b.merchant_id, b.occurred_at, b.amount, b.channel, b.status)


class AnalyzeUpload:
    def __init__(self, store: UploadStore) -> None:
        self._store = store

    def execute(self, scope: MerchantScope, rows: Sequence[tuple[int, dict[str, object]]],
                *, source_name: str, sha256: str) -> UploadAnalysis:
        category_default = self._store.merchant_category(scope.merchant_id) or "—"
        result = UploadAnalysis(source_name, sha256, len(rows))
        result.previous_batch = self._store.batch_with_hash(scope.merchant_id, sha256)
        errors = result.errors
        candidates: list[tuple[int, Transaction]] = []
        seen: dict[str, int] = {}

        for number, raw in rows:
            raw = dict(raw)
            row_errors: list[RowError] = []
            mid = str(raw.get("merchant_id") or "").strip()
            if mid and mid != scope.merchant_id:
                row_errors.append(RowError(number, "merchant_id",
                                           f"Belongs to merchant '{mid}': you can only import your own"))
            raw["merchant_id"] = scope.merchant_id
            if raw.get("category") in (None, "") or not str(raw.get("category")).strip():
                raw["category"] = category_default
            elif len(str(raw["category"]).strip()) > 100:
                row_errors.append(RowError(number, "category", "Longer than 100 characters"))
            tid = str(raw.get("transaction_id") or "").strip()
            if tid and not _ID_RE.match(tid):
                row_errors.append(RowError(number, "transaction_id",
                                           "Use 1-64 characters: letters, digits and . _ : / -"))
            if raw.get("amount") not in (None, ""):
                msg = _check_amount_text(raw["amount"])
                if msg:
                    row_errors.append(RowError(number, "amount", msg))
            tx, parse_errors = parse_row(raw, number, data_origin=DataOrigin.MERCHANT_UPLOAD)
            row_errors.extend(parse_errors)
            if row_errors or tx is None:
                errors.extend(row_errors)
                continue
            if tx.transaction_id in seen:
                errors.append(RowError(number, "transaction_id",
                                       f"Duplicate of row {seen[tx.transaction_id]} in this file"))
                continue
            seen[tx.transaction_id] = number
            candidates.append((number, tx))

        existing = self._store.existing_by_id(seen)
        for number, tx in candidates:
            stored = existing.get(tx.transaction_id)
            if stored is None:
                result.new_rows.append(tx)
            elif stored.merchant_id != scope.merchant_id:
                errors.append(RowError(number, "transaction_id",
                                       "This transaction ID is already used; IDs must be unique"))
            elif _same(stored, tx):
                result.skipped_rows += 1
            else:
                errors.append(RowError(number, "transaction_id",
                                       "Already imported with different values; "
                                       "history is never overwritten"))
        errors.sort(key=lambda e: e.row_number)
        return result


class CommitUpload:
    def __init__(self, store: UploadStore, audit: AuditLog,
                 clock: Callable[[], datetime] = lambda: datetime.now(UTC),
                 id_factory: Callable[[], str] = lambda: uuid4().hex) -> None:
        self._store, self._audit, self._clock, self._ids = store, audit, clock, id_factory

    def execute(self, scope: MerchantScope, analysis: UploadAnalysis) -> ImportOutcome:
        if scope.role != "owner":
            raise Forbidden("Only the merchant owner can import transactions")
        if analysis.errors:
            raise DomainError(f"The file has {len(analysis.errors)} invalid row(s); nothing was imported")
        if not analysis.new_rows:
            return ImportOutcome(None, 0, analysis.skipped_rows)
        batch = ImportBatch(self._ids(), analysis.source_name[:255], DataOrigin.MERCHANT_UPLOAD,
                            self._clock(), len(analysis.new_rows), merchant_id=scope.merchant_id,
                            uploaded_by=scope.user_id,
                            file_sha256=analysis.sha256, skipped_rows=analysis.skipped_rows)
        rows = [dataclasses.replace(t, source_batch_id=batch.batch_id) for t in analysis.new_rows]
        self._store.save_batch(batch, rows)
        self._audit.record(scope.user_id, "transactions.imported",
                           f"{scope.merchant_id}:{batch.batch_id}:{len(rows)} rows")
        return ImportOutcome(batch.batch_id, len(rows), analysis.skipped_rows)


class ListImports:
    def __init__(self, store: UploadStore) -> None:
        self._store = store

    def execute(self, scope: MerchantScope) -> list[BatchSummary]:
        return self._store.batches_for(scope)
