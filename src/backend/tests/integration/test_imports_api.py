"""Merchant file import over HTTP: preview writes nothing, import is all-or-nothing, scoped, idempotent."""

import io

from openpyxl import Workbook
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AuditEventRow, ImportBatchRow, TransactionRow

PREVIEW, IMPORT = "/api/v1/imports/preview", "/api/v1/imports"
OCTET = {"Content-Type": "application/octet-stream"}
GOOD = (
    "Transaction ID;Date;Montant;Canal;Statut\n"
    "U1;2026-11-19 10:00;1500,00;TPE;Accepté\n"
    "U2;19/11/2026 11:30;250.50;E-commerce;Declined\n"
)


def post(c, url, body: bytes, name="export.csv", **params):
    return c.post(url, params={"filename": name, **params}, content=body, headers=OCTET)


def tx_ids(engine, merchant):
    with Session(engine) as s:
        ids = select(TransactionRow.transaction_id).where(TransactionRow.merchant_id == merchant)
        return set(s.scalars(ids))


def test_preview_maps_french_headers_and_writes_nothing(login, seeded):
    c = login()
    r = post(c, PREVIEW, GOOD.encode())
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["file"]["delimiter"] == ";" and p["missing_fields"] == []
    assert p["mapping"]["amount"] == "Montant" and p["new_rows"] == 2 and p["can_import"]
    assert p["sample"][0]["amount"]["amount"] == "1500.00"
    assert "U1" not in tx_ids(seeded, "M1")


def test_import_is_scoped_audited_and_idempotent(login, seeded):
    c = login()
    r = post(c, IMPORT, GOOD.encode())
    assert r.status_code == 201, r.text
    assert r.json()["imported_rows"] == 2
    assert {"U1", "U2"} <= tx_ids(seeded, "M1")
    with Session(seeded) as s:
        batch = s.scalar(select(ImportBatchRow).where(ImportBatchRow.merchant_id == "M1"))
        assert batch.data_origin == "merchant_upload" and batch.file_sha256
        assert s.scalar(select(AuditEventRow).where(AuditEventRow.action == "transactions.imported"))
    again = post(c, PREVIEW, GOOD.encode()).json()  # same file again: nothing new, flagged
    assert again["new_rows"] == 0 and again["skipped_rows"] == 2 and not again["can_import"]
    assert again["previously_imported_at"] is not None
    assert post(c, IMPORT, GOOD.encode()).json() == {"batch_id": None, "imported_rows": 0, "skipped_rows": 2}
    history = c.get(IMPORT).json()
    assert history[0]["merchant_upload"] and history[0]["rows_for_merchant"] == 2
    assert all(b["rows_for_merchant"] > 0 for b in history)


def test_any_invalid_row_refuses_the_whole_file(login, seeded):
    c = login()
    body = GOOD + ("U3;2026-11-19;abc;TPE;Accepted\nU4;2026-11-19;1,234;TPE;Accepted\n"
                   "U1;2026-11-19;5;TPE;Accepted\n")
    p = post(c, PREVIEW, body.encode()).json()
    fields = {(e["row_number"], e["field"]) for e in p["errors"]}
    assert (4, "amount") in fields and (5, "amount") in fields and (6, "transaction_id") in fields
    assert not p["can_import"]
    r = post(c, IMPORT, body.encode())
    assert r.status_code == 422
    assert not {"U1", "U2"} & tx_ids(seeded, "M1")  # nothing written


def test_rows_of_another_merchant_and_foreign_ids_are_refused(login, seeded):
    c = login()
    body = "transaction_id,merchant_id,date,amount,channel,status\nZ1,M2,2026-11-19,10,POS,Accepted\n"
    e = post(c, PREVIEW, body.encode()).json()["errors"]
    assert e[0]["field"] == "merchant_id"
    clash = "transaction_id,date,amount,channel,status\nX1,2026-11-19,10,POS,Accepted\n"  # X1 is M2's
    e2 = post(c, PREVIEW, clash.encode()).json()["errors"]
    assert e2[0]["field"] == "transaction_id" and "M2" not in e2[0]["message"]
    changed = "transaction_id,date,amount,channel,status\nT1,2026-11-18 10:00,999,POS,Accepted\n"
    assert "never overwritten" in post(c, PREVIEW, changed.encode()).json()["errors"][0]["message"]


def test_missing_columns_and_manual_mapping(login):
    c = login()
    body = "ref,when,value,via,result\nV1,2026-11-19,10,POS,Accepted\n"
    p = post(c, PREVIEW, body.encode()).json()
    assert set(p["missing_fields"]) == {"transaction_id", "occurred_at", "amount", "channel", "status"}
    mapping = ('{"transaction_id":"ref","occurred_at":"when","amount":"value",'
               '"channel":"via","status":"result"}')
    p2 = post(c, PREVIEW, body.encode(), mapping=mapping).json()
    assert p2["missing_fields"] == [] and p2["can_import"]
    assert post(c, PREVIEW, body.encode(), mapping='{"amount":"nope"}').json()["code"] == "bad_mapping"


def test_xlsx_upload(login, seeded):
    wb = Workbook()
    ws = wb.active
    ws.append(["Transaction ID", "Date", "Amount", "Channel", "Status", "Category"])
    ws.append(["W1", "2026-11-19 09:00:00", 1200.5, "Contactless", "Accepted", "Retail"])
    buf = io.BytesIO()
    wb.save(buf)
    r = post(login(), IMPORT, buf.getvalue(), name="ventes.xlsx")
    assert r.status_code == 201, r.text
    assert "W1" in tx_ids(seeded, "M1")


def test_bad_files_are_refused_safely(login):
    c = login()
    assert post(c, PREVIEW, b"x", name="evil.exe").json()["code"] == "unsupported_type"
    assert post(c, PREVIEW, b"not a zip", name="fake.xlsx").json()["code"] == "not_xlsx"
    assert post(c, PREVIEW, b"", name="a.csv").json()["code"] == "empty"
    assert post(c, PREVIEW, b"\x00\x01binary", name="a.csv").json()["code"] == "not_csv"
    big = b"a,b\n" + b"1,2\n" * (6 * 1024 * 1024 // 4)
    assert post(c, PREVIEW, big).status_code == 413


def test_import_requires_auth_and_owner(client, login, seeded):
    assert post(client, PREVIEW, GOOD.encode()).status_code == 401
    with Session(seeded) as s, s.begin():
        from app.db.models import UserMerchantAccessRow, UserRow
        uid = s.scalar(select(UserRow.id).where(UserRow.email == "two@test.dz"))
        s.get(UserMerchantAccessRow, (uid, "M2")).role = "staff"
    c = login("two@test.dz", "pw-two")
    assert post(c, PREVIEW, GOOD.encode()).status_code == 200  # staff may check a file
    assert post(c, IMPORT, GOOD.encode()).status_code == 403  # but not import it
    assert c.get(IMPORT).status_code == 200


def test_cross_site_upload_is_refused(login):
    c = login()
    r = c.post(IMPORT, params={"filename": "a.csv"}, content=GOOD.encode(),
               headers={**OCTET, "Origin": "https://evil.example"})
    assert r.status_code == 403
