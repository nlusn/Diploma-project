"""Admin login (FR14): passwords are stored only as bcrypt hashes."""
from functools import cache

import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import AdminUser

MAX_PASSWORD_BYTES = 72          # bcrypt ignores anything after 72 bytes, so longer passwords are refused


def hash_password(password: str) -> str:
    raw = password.encode()
    if len(raw) > MAX_PASSWORD_BYTES:
        raise ValueError("password is longer than 72 bytes")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode()


@cache
def _dummy_hash() -> str:
    return hash_password("timing-equaliser")


def authenticate(db: Session, username: str, password: str) -> AdminUser | None:
    user = db.scalar(select(AdminUser).where(AdminUser.username == username))
    raw = password.encode()
    if len(raw) > MAX_PASSWORD_BYTES:
        return None
    # check a dummy hash for unknown users too, so the response time does not reveal which usernames exist
    ok = bcrypt.checkpw(raw, (user.password_hash if user else _dummy_hash()).encode())
    return user if user and ok else None
