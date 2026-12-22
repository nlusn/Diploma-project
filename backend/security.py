"""Admin login (FR14): passwords are stored only as bcrypt hashes."""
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


def authenticate(db: Session, username: str, password: str) -> AdminUser | None:
    user = db.scalar(select(AdminUser).where(AdminUser.username == username))
    raw = password.encode()
    if user is None or len(raw) > MAX_PASSWORD_BYTES:
        return None
    return user if bcrypt.checkpw(raw, user.password_hash.encode()) else None
