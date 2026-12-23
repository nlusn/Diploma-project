"""Admin endpoints for the admin web panel: login (FR14) and machine entries (FR13).

Changes are read from the database on the next request, so they appear in the app without a restart.
"""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend import crud
from backend.config import Settings
from backend.deps import get_db, get_settings
from backend.models import Machine
from backend.schemas import MachineCard, MachineIn, Token
from backend.security import authenticate, create_token, require_admin

router = APIRouter(prefix="/admin", tags=["admin"])
protected = APIRouter(prefix="/admin/machines", tags=["admin"], dependencies=[Depends(require_admin)],
                      responses={401: {"description": "not_authenticated, invalid_token or token_expired"}})

NOT_FOUND = {404: {"description": "machine_not_found"}}
CONFLICT = {409: {"description": "class_label_exists"}}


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


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="class_label_exists")


@protected.get("", response_model=list[MachineCard])
def list_entries(db: Session = Depends(get_db)):
    return [crud.card(m) for m in crud.list_machines(db)]


@protected.post("", response_model=MachineCard, status_code=201, responses=CONFLICT)
def create_entry(data: MachineIn, db: Session = Depends(get_db)):
    if crud.get_by_label(db, data.class_label):
        raise HTTPException(status_code=409, detail="class_label_exists")
    machine = crud.save(db, data)
    _commit(db)
    return crud.card(machine)


@protected.get("/{machine_id}", response_model=MachineCard, responses=NOT_FOUND)
def get_entry(machine_id: int, db: Session = Depends(get_db)):
    return crud.card(_get(db, machine_id))


@protected.put("/{machine_id}", response_model=MachineCard, responses=NOT_FOUND | CONFLICT)
def replace_entry(machine_id: int, data: MachineIn, db: Session = Depends(get_db)):
    machine = _get(db, machine_id)
    other = crud.get_by_label(db, data.class_label)
    if other is not None and other.id != machine_id:
        raise HTTPException(status_code=409, detail="class_label_exists")
    crud.save(db, data, machine)
    _commit(db)
    return crud.card(machine)


@protected.delete("/{machine_id}", status_code=204, responses=NOT_FOUND)
def delete_entry(machine_id: int, db: Session = Depends(get_db)):
    db.delete(_get(db, machine_id))
    db.commit()
    return Response(status_code=204)
