"""Admin login (FR14): bcrypt password hashes and short-lived signed bearer tokens."""
from datetime import UTC, datetime, timedelta
from functools import cache

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.deps import get_db, get_settings
from backend.models import AdminUser

ALGORITHM = "HS256"
MAX_PASSWORD_BYTES = 72          # bcrypt ignores anything after 72 bytes, so longer passwords are refused
oauth2 = OAuth2PasswordBearer(tokenUrl="/admin/login", auto_error=False)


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


def create_token(username: str, settings: Settings) -> tuple[str, int]:
    lifetime = timedelta(minutes=settings.token_minutes)
    now = datetime.now(UTC)
    token = jwt.encode({"sub": username, "iat": now, "exp": now + lifetime}, settings.secret_key, ALGORITHM)
    return token, int(lifetime.total_seconds())


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail=detail, headers={"WWW-Authenticate": "Bearer"})


def require_admin(token: str | None = Depends(oauth2), db: Session = Depends(get_db),
                  settings: Settings = Depends(get_settings)) -> AdminUser:
    if not token:
        raise _unauthorized("not_authenticated")
    try:
        claims = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})
    except jwt.ExpiredSignatureError:
        raise _unauthorized("token_expired")
    except jwt.PyJWTError:
        raise _unauthorized("invalid_token")
    user = db.scalar(select(AdminUser).where(AdminUser.username == claims["sub"]))
    if user is None:                          # the account was removed after the token was issued
        raise _unauthorized("invalid_token")
    return user
