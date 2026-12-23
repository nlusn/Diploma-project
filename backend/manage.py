"""Command-line tasks: create an admin account, or reload the knowledge base from the seed.

    python -m backend.manage create-admin <username>      asks for the password
    python -m backend.manage seed [--reset]

For a non-interactive setup, the password can come from EQUIPSCAN_ADMIN_PASSWORD.
"""
import argparse
import getpass
import os
import sys

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from backend import seed
from backend.config import Settings
from backend.database import make_engine
from backend.models import AdminUser, Base
from backend.security import MAX_PASSWORD_BYTES, hash_password

MIN_PASSWORD = 10


def _password() -> str:
    pw = os.environ.get("EQUIPSCAN_ADMIN_PASSWORD")
    if pw is None:
        pw = getpass.getpass("Password: ")
        if getpass.getpass("Repeat: ") != pw:
            sys.exit("Passwords differ.")
    if not MIN_PASSWORD <= len(pw.encode()) <= MAX_PASSWORD_BYTES:
        sys.exit(f"The password must be {MIN_PASSWORD} to {MAX_PASSWORD_BYTES} bytes long.")
    return pw


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="python -m backend.manage")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("create-admin", help="create an admin account, or set a new password for it")
    p.add_argument("username")
    p = sub.add_parser("seed", help="load seed.json into an empty database")
    p.add_argument("--reset", action="store_true", help="delete all machine entries first")
    args = ap.parse_args(argv)

    settings = Settings.from_env()
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)
    with sessionmaker(engine)() as db:
        if args.cmd == "create-admin":
            user = db.scalar(select(AdminUser).where(AdminUser.username == args.username))
            if user is None:
                user = AdminUser(username=args.username)
                db.add(user)
            user.password_hash = hash_password(_password())
            db.commit()
            print(f"Admin account '{args.username}' is ready.")
        else:
            n = seed.reset(db, settings.seed_path) if args.reset else seed.seed_if_empty(db, settings.seed_path)
            print(f"Loaded {n} machine entries." if n else "The database already has entries; nothing loaded.")


if __name__ == "__main__":
    main()
