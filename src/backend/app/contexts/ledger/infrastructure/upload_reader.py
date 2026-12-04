"""Read a merchant-uploaded CSV or XLSX held in memory, defensively.

Only reading happens here: header detection, delimiter/encoding sniffing and the column mapping.
Validation of each value is the domain's job (row_parsing.parse_row).

Defences: size cap (checked by the API before this runs), row cap, extension + magic-byte check,
zip-bomb guard on .xlsx (total uncompressed size), read-only openpyxl with formulas NOT evaluated
(data_only reads cached values; a formula string is never executed), no macros (.xlsm refused).
"""

from __future__ import annotations

import csv
import io
import zipfile
from dataclasses import dataclass, field

from openpyxl import load_workbook

from app.contexts.ledger.infrastructure.file_sources import HEADER_ALIASES
from app.shared.domain.enums import normalize_token

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_ROWS = 50_000
MAX_XLSX_UNCOMPRESSED = 60 * 1024 * 1024
SUPPORTED_EXTENSIONS = (".csv", ".xlsx")

# Canonical fields a merchant upload may carry. merchant_id and category are optional: they default
# to the signed-in merchant and its profile category.
UPLOAD_REQUIRED = ("transaction_id", "occurred_at", "amount", "channel", "status")
UPLOAD_OPTIONAL = ("merchant_id", "category", "customer_token")
UPLOAD_FIELDS = UPLOAD_REQUIRED + UPLOAD_OPTIONAL


class UploadRejected(ValueError):
    """The file as a whole cannot be read (wrong type, too big, unreadable). Message is user-safe."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass
class ParsedUpload:
    headers: list[str]
    mapping: dict[str, str]  # canonical field -> header text
    missing: list[str]  # required fields with no column
    rows: list[tuple[int, dict[str, object]]] = field(default_factory=list)  # (sheet row number, values)
    delimiter: str | None = None
    encoding: str | None = None
    sheet: str | None = None


def _clean_header(h: object) -> str:
    return str(h).strip() if h is not None else ""


def auto_mapping(headers: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for h in headers:
        canonical = HEADER_ALIASES.get(normalize_token(h))
        if canonical in UPLOAD_FIELDS and canonical not in mapping:
            mapping[canonical] = h
    return mapping


def _resolve_mapping(headers: list[str], overrides: dict[str, str] | None) -> dict[str, str]:
    mapping = auto_mapping(headers)
    for fld, header in (overrides or {}).items():
        if fld not in UPLOAD_FIELDS:
            raise UploadRejected("bad_mapping", f"Unknown field '{fld}' in the column mapping")
        if header in ("", None):
            mapping.pop(fld, None)
            continue
        if header not in headers:
            raise UploadRejected("bad_mapping", f"Column '{header}' is not in the file")
        mapping[fld] = header
    used = [h for h in mapping.values()]
    if len(used) != len(set(used)):
        raise UploadRejected("bad_mapping", "One column is mapped to two fields")
    return mapping


def _decode(content: bytes) -> tuple[str, str]:
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return content.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise UploadRejected("encoding", "The CSV file must be UTF-8 (or Windows-1252) text")


def _csv(content: bytes) -> tuple[list[str], list[list[object]], str, str]:
    if b"\x00" in content[:4096]:
        raise UploadRejected("not_csv", "This file is not a text CSV file")
    text, enc = _decode(content)
    first_line = text.split("\n", 1)[0]
    delimiter = max((";", ",", "\t"), key=first_line.count)
    if first_line.count(delimiter) == 0:
        raise UploadRejected("no_columns", "No column separator found on the first line")
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter)
    try:
        headers = [_clean_header(h) for h in next(reader)]
    except StopIteration as exc:
        raise UploadRejected("empty", "The file is empty") from exc
    body: list[list[object]] = []
    for values in reader:
        body.append(list(values))
        if len(body) > MAX_ROWS:
            raise UploadRejected("too_many_rows", f"More than {MAX_ROWS} rows; split the file")
    return headers, body, delimiter, enc


def _xlsx(content: bytes) -> tuple[list[str], list[list[object]], str]:
    if not content.startswith(b"PK"):
        raise UploadRejected("not_xlsx", "This file is not a valid .xlsx workbook")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            names = zf.namelist()
            if sum(i.file_size for i in zf.infolist()) > MAX_XLSX_UNCOMPRESSED:
                raise UploadRejected("too_large", "The workbook expands to an unreasonable size")
            if any(n.lower().endswith("vbaproject.bin") for n in names):
                raise UploadRejected("macros", "Workbooks with macros are not accepted")
        wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except UploadRejected:
        raise
    except Exception as exc:  # corrupt zip / not a workbook: never leak parser internals
        raise UploadRejected("not_xlsx", "This file is not a valid .xlsx workbook") from exc
    try:
        ws = wb["Transactions"] if "Transactions" in wb.sheetnames else wb.worksheets[0]
        rows = ws.iter_rows(values_only=True)
        try:
            headers = [_clean_header(h) for h in next(rows)]
        except StopIteration as exc:
            raise UploadRejected("empty", "The workbook's first sheet is empty") from exc
        body: list[list[object]] = []
        for values in rows:
            body.append(list(values))
            if len(body) > MAX_ROWS:
                raise UploadRejected("too_many_rows", f"More than {MAX_ROWS} rows; split the file")
        return headers, body, ws.title
    finally:
        wb.close()


def read_upload(content: bytes, filename: str, overrides: dict[str, str] | None = None) -> ParsedUpload:
    name = filename.lower().strip()
    if not name.endswith(SUPPORTED_EXTENSIONS):
        raise UploadRejected("unsupported_type", "Only .csv and .xlsx files are supported")
    if not content:
        raise UploadRejected("empty", "The file is empty")
    if len(content) > MAX_UPLOAD_BYTES:
        raise UploadRejected("too_large", "The file is larger than 5 MB")

    delimiter = encoding = sheet = None
    if name.endswith(".csv"):
        headers, body, delimiter, encoding = _csv(content)
    else:
        headers, body, sheet = _xlsx(content)

    while headers and headers[-1] == "":
        headers.pop()
    if not headers:
        raise UploadRejected("no_columns", "The first row must contain the column names")
    if len(set(headers)) != len(headers):
        raise UploadRejected("duplicate_headers", "Two columns have the same name")

    mapping = _resolve_mapping(headers, overrides)
    index = {h: i for i, h in enumerate(headers)}
    parsed = ParsedUpload(headers, mapping, [f for f in UPLOAD_REQUIRED if f not in mapping],
                          delimiter=delimiter, encoding=encoding, sheet=sheet)
    for number, values in enumerate(body, start=2):
        if all(v is None or str(v).strip() == "" for v in values):
            continue
        parsed.rows.append((number, {
            fld: (values[index[h]] if index[h] < len(values) else None) for fld, h in mapping.items()
        }))
    return parsed
