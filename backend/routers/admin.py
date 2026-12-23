"""Admin endpoints for the admin web panel: login (FR14). Machine entries (FR13) follow."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.deps import get_db, get_settings
from backend.schemas import Token
from backend.security import authenticate, create_token

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/login", response_model=Token, responses={401: {"description": "wrong_credentials"}})
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db),
          settings: Settings = Depends(get_settings)):
    user = authenticate(db, form.username, form.password)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="wrong_credentials",
                            headers={"WWW-Authenticate": "Bearer"})
    token, expires_in = create_token(user.username, settings)
    return Token(access_token=token, expires_in=expires_in)
