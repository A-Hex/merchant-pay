"""Merchant-facing file import: preview (no write), import (all-or-nothing), history.

The file is sent as the raw request body (Content-Type: application/octet-stream) with its name in
the query string. A raw body is not a CORS-safelisted content type, so a cross-site page cannot
send it without a preflight the CORS allowlist refuses; the Origin check adds a second barrier.
The server re-reads and re-validates the file on import: the preview is never trusted.
"""

import hashlib
import json
from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError

from app.container import get_analyze_upload, get_commit_upload, get_list_imports, get_scope
from app.contexts.ledger.application.merchant_import import (
    MAX_REPORTED_ERRORS,
    SAMPLE_ROWS,
    AnalyzeUpload,
    CommitUpload,
    ListImports,
    UploadAnalysis,
)
from app.contexts.ledger.infrastructure.upload_reader import (
    MAX_ROWS,
    MAX_UPLOAD_BYTES,
    UPLOAD_OPTIONAL,
    UPLOAD_REQUIRED,
    ParsedUpload,
    UploadRejected,
    read_upload,
)
from app.shared.api.schemas import MoneyOut
from app.shared.domain.enums import Channel, DataOrigin, TransactionStatus
from app.shared.domain.errors import (
    DomainError,
    Forbidden,
    InvalidStateTransition,
    InvalidUpload,
    PayloadTooLarge,
)
from app.shared.domain.merchant_scope import MerchantScope

router = APIRouter(prefix="/imports", tags=["imports"])


async def upload_body(request: Request) -> bytes:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_UPLOAD_BYTES:
        raise PayloadTooLarge("The file is larger than 5 MB")
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_UPLOAD_BYTES:
            raise PayloadTooLarge("The file is larger than 5 MB")
        chunks.append(chunk)
    return b"".join(chunks)


def _overrides(mapping: str | None) -> dict[str, str] | None:
    if not mapping:
        return None
    try:
        value = json.loads(mapping)
    except ValueError as exc:
        raise InvalidUpload("bad_mapping", "The column mapping is not valid JSON") from exc
    if not isinstance(value, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
        raise InvalidUpload("bad_mapping", "The column mapping must map field names to column names")
    return value


def _read(content: bytes, filename: str, mapping: str | None) -> ParsedUpload:
    try:
        return read_upload(content, filename, _overrides(mapping))
    except UploadRejected as exc:
        raise InvalidUpload(exc.code, str(exc)) from exc


class RowErrorOut(BaseModel):
    row_number: int
    field: str
    message: str


class PreviewRowOut(BaseModel):
    transaction_id: str
    occurred_at: datetime
    amount: MoneyOut
    channel: Channel
    status: TransactionStatus
    category: str


class FileInfoOut(BaseModel):
    delimiter: str | None
    encoding: str | None
    sheet: str | None


class ImportPreviewOut(BaseModel):
    source_name: str
    file: FileInfoOut
    headers: list[str]
    mapping: dict[str, str]
    required_fields: list[str]
    optional_fields: list[str]
    missing_fields: list[str]
    total_rows: int
    new_rows: int
    skipped_rows: int
    error_count: int
    errors: list[RowErrorOut]
    sample: list[PreviewRowOut]
    previously_imported_at: datetime | None
    can_import: bool
    limits: dict[str, int]


class ImportResultOut(BaseModel):
    batch_id: str | None
    imported_rows: int
    skipped_rows: int


class ImportBatchOut(BaseModel):
    batch_id: str
    source_name: str
    data_origin: DataOrigin
    imported_at: datetime
    rows_for_merchant: int
    skipped_rows: int
    merchant_upload: bool
    uploaded_by_me: bool


def _analyse(scope: MerchantScope, content: bytes, filename: str, mapping: str | None,
             uc: AnalyzeUpload) -> tuple[ParsedUpload, UploadAnalysis | None]:
    parsed = _read(content, filename, mapping)
    if parsed.missing:
        return parsed, None
    return parsed, uc.execute(scope, parsed.rows, source_name=filename.strip()[:255],
                              sha256=hashlib.sha256(content).hexdigest())


@router.post("/preview", response_model=ImportPreviewOut)
def preview_import(filename: str = Query(min_length=1, max_length=255), mapping: str | None = Query(None),
                   content: bytes = Depends(upload_body), scope: MerchantScope = Depends(get_scope),
                   uc: AnalyzeUpload = Depends(get_analyze_upload)) -> ImportPreviewOut:
    """Read and validate the file. Writes nothing."""
    parsed, a = _analyse(scope, content, filename, mapping, uc)
    return ImportPreviewOut(
        source_name=filename.strip()[:255],
        file=FileInfoOut(delimiter=parsed.delimiter, encoding=parsed.encoding, sheet=parsed.sheet),
        headers=parsed.headers, mapping=parsed.mapping,
        required_fields=list(UPLOAD_REQUIRED), optional_fields=list(UPLOAD_OPTIONAL),
        missing_fields=parsed.missing, total_rows=len(parsed.rows),
        new_rows=len(a.new_rows) if a else 0, skipped_rows=a.skipped_rows if a else 0,
        error_count=len(a.errors) if a else 0,
        errors=[RowErrorOut(row_number=e.row_number, field=e.field, message=e.message)
                for e in (a.errors[:MAX_REPORTED_ERRORS] if a else [])],
        sample=[PreviewRowOut(transaction_id=t.transaction_id, occurred_at=t.occurred_at,
                              amount=MoneyOut.of(t.amount), channel=t.channel, status=t.status,
                              category=t.category) for t in (a.new_rows[:SAMPLE_ROWS] if a else [])],
        previously_imported_at=a.previous_batch.imported_at if a and a.previous_batch else None,
        can_import=bool(a and a.can_import),
        limits={"max_bytes": MAX_UPLOAD_BYTES, "max_rows": MAX_ROWS},
    )


@router.post("", response_model=ImportResultOut, status_code=201)
def run_import(filename: str = Query(min_length=1, max_length=255), mapping: str | None = Query(None),
               content: bytes = Depends(upload_body), scope: MerchantScope = Depends(get_scope),
               analyse: AnalyzeUpload = Depends(get_analyze_upload),
               commit: CommitUpload = Depends(get_commit_upload)) -> ImportResultOut:
    """Re-validate server-side, then import every new row in one transaction, or nothing."""
    if scope.role != "owner":  # before reading rows: staff get a clear 403 (CommitUpload re-checks)
        raise Forbidden("Only the merchant owner can import transactions")
    parsed, a = _analyse(scope, content, filename, mapping, analyse)
    if a is None:
        raise DomainError(f"Missing required column(s): {', '.join(parsed.missing)}")
    try:
        out = commit.execute(scope, a)
    except IntegrityError as exc:  # a concurrent import stored the same IDs first
        raise InvalidStateTransition(
            "Another import stored some of these transactions; preview again") from exc
    return ImportResultOut(batch_id=out.batch_id, imported_rows=out.imported_rows,
                           skipped_rows=out.skipped_rows)


@router.get("", response_model=list[ImportBatchOut])
def list_imports(scope: MerchantScope = Depends(get_scope),
                 uc: ListImports = Depends(get_list_imports)) -> list[ImportBatchOut]:
    """Provenance: every batch that holds this merchant's transactions."""
    return [ImportBatchOut(batch_id=b.batch_id, source_name=b.source_name, data_origin=b.data_origin,
                           imported_at=b.imported_at, rows_for_merchant=b.rows_for_merchant,
                           skipped_rows=b.skipped_rows, merchant_upload=b.merchant_upload,
                           uploaded_by_me=b.uploaded_by_me) for b in uc.execute(scope)]
