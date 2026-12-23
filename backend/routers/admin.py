"""Admin endpoints for the admin web panel: login (FR14) and machine entries (FR13).

Changes are read from the database on the next request, so they appear in the app without a restart.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend import crud
from backend.config import Settings
from backend.deps import get_db, get_settings
from backend.models import Machine
from backend.schemas import MachineCard, Token
from backend.security import authenticate, create_token, require_admin

router = APIRouter(prefix="/admin", tags=["admin"])
protected = APIRouter(prefix="/admin/machines", tags=["admin"], dependencies=[Depends(require_admin)],
                      responses={401: {"description": "not_authenticated, invalid_token or token_expired"}})

NOT_FOUND = {404: {"description": "machine_not_found"}}


@router.post("/login", response_model=Token, responses={401: {"description": "wrong_credentials"}})
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db),
          settings: Settings = Depends(get_settings)):
    user = authenticate(db, form.username, form.password)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="wrong_credentials",
                            headers={"WWW-Authenticate": "Bearer"})
    token, expires_in = create_token(user.username, settings)
    return Token(access_token=token, expires_in=expires_in)


def _get(db: Session, machine_id: int) -> Machine:
    machine = db.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=404, detail="machine_not_found")
    return machine


@protected.get("", response_model=list[MachineCard])
def list_entries(db: Session = Depends(get_db)):
    return [crud.card(m) for m in crud.list_machines(db)]


@protected.get("/{machine_id}", response_model=MachineCard, responses=NOT_FOUND)
def get_entry(machine_id: int, db: Session = Depends(get_db)):
    return crud.card(_get(db, machine_id))
