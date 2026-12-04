"""Administrator command line (no web admin UI exists). Run inside the API container or locally:

    python -m app.ops.admin create-merchant --id M-0001 --name "Épicerie Exemple" --category Épicerie
    python -m app.ops.admin create-user --email owner@example.dz --merchant-id M-0001 [--role owner|staff]
    python -m app.ops.admin set-password --email owner@example.dz
    python -m app.ops.admin demo-requests [--all]

Passwords are read from the terminal without echo (or from stdin with --password-stdin) and are
never accepted as command-line arguments, so they do not end up in shell history.
"""

import argparse
import getpass
import sys

from sqlalchemy import select

from app.container import _session_factory, get_password_hasher
from app.db.models import DemoRequestRow, MerchantRow, UserMerchantAccessRow, UserRow
from app.seed.accounts import ensure_merchant

MIN_PASSWORD = 12


def _read_password(from_stdin: bool) -> str:
    if from_stdin:
        password = sys.stdin.readline().rstrip("\n")
    else:
        password = getpass.getpass("New password: ")
        if getpass.getpass("Repeat password: ") != password:
            raise SystemExit("Passwords do not match.")
    if len(password) < MIN_PASSWORD:
        raise SystemExit(f"Password must be at least {MIN_PASSWORD} characters.")
    return password


def create_merchant(a: argparse.Namespace) -> None:
    with _session_factory()() as s, s.begin():
        if s.get(MerchantRow, a.id) is not None:
            raise SystemExit(f"Merchant {a.id} already exists.")
        ensure_merchant(s, a.id, a.name, a.category)
    print(f"Merchant {a.id} created.")


def create_user(a: argparse.Namespace) -> None:
    email = a.email.strip().lower()
    with _session_factory()() as s, s.begin():
        if s.get(MerchantRow, a.merchant_id) is None:
            raise SystemExit(f"Merchant {a.merchant_id} does not exist; create it first.")
        user = s.scalar(select(UserRow).where(UserRow.email == email))
        if user is None:
            password_hash = get_password_hasher().hash(_read_password(a.password_stdin))
            user = UserRow(email=email, password_hash=password_hash, status="active")
            s.add(user)
            s.flush()
        if s.get(UserMerchantAccessRow, (user.id, a.merchant_id)) is not None:
            raise SystemExit(f"{email} already has access to {a.merchant_id}.")
        s.add(UserMerchantAccessRow(user_id=user.id, merchant_id=a.merchant_id, role=a.role))
    print(f"{email} can now sign in to {a.merchant_id} as {a.role}.")


def set_password(a: argparse.Namespace) -> None:
    email = a.email.strip().lower()
    with _session_factory()() as s, s.begin():
        user = s.scalar(select(UserRow).where(UserRow.email == email))
        if user is None:
            raise SystemExit(f"No user {email}.")
        user.password_hash = get_password_hasher().hash(_read_password(a.password_stdin))
    print(f"Password updated for {email}. Existing sessions stay valid until they expire (JWT_TTL_MINUTES).")


def demo_requests(a: argparse.Namespace) -> None:
    with _session_factory()() as s, s.begin():
        stmt = select(DemoRequestRow).order_by(DemoRequestRow.created_at.desc())
        if not a.all:
            stmt = stmt.where(DemoRequestRow.status == "new")
        rows = s.scalars(stmt).all()
        for r in rows:
            phone = f" · {r.phone}" if r.phone else ""
            print(f"#{r.id} {r.created_at:%Y-%m-%d %H:%M} [{r.locale}] {r.name} · {r.organization} · "
                  f"{r.email}{phone}\n    {r.message or '(no message)'}")
            if a.mark_handled:
                r.status = "handled"
        print(f"{len(rows)} request(s).")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m app.ops.admin", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(required=True)
    c = sub.add_parser("create-merchant")
    c.add_argument("--id", required=True)
    c.add_argument("--name", required=True)
    c.add_argument("--category", default="")
    c.set_defaults(fn=create_merchant)
    u = sub.add_parser("create-user")
    u.add_argument("--email", required=True)
    u.add_argument("--merchant-id", required=True)
    u.add_argument("--role", choices=["owner", "staff"], default="owner")
    u.add_argument("--password-stdin", action="store_true")
    u.set_defaults(fn=create_user)
    pw = sub.add_parser("set-password")
    pw.add_argument("--email", required=True)
    pw.add_argument("--password-stdin", action="store_true")
    pw.set_defaults(fn=set_password)
    d = sub.add_parser("demo-requests")
    d.add_argument("--all", action="store_true", help="include handled requests")
    d.add_argument("--mark-handled", action="store_true", help="mark the listed requests as handled")
    d.set_defaults(fn=demo_requests)
    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
