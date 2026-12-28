"""Read-only machine list for the apps: lets the app show a card again, or let the user pick a machine."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend import crud
from backend.deps import get_db
from backend.schemas import MachineCard, MachineSummary

router = APIRouter(prefix="/machines", tags=["app"])


@router.get("", response_model=list[MachineSummary])
def list_machines(db: Session = Depends(get_db)):
    return [crud.summary(m) for m in crud.list_machines(db)]


@router.get("/{class_label}", response_model=MachineCard, responses={404: {"description": "machine_not_found"}})
def get_machine(class_label: str, db: Session = Depends(get_db)):
    machine = crud.get_by_label(db, class_label)
    if machine is None:
        raise HTTPException(status_code=404, detail="machine_not_found")
    return crud.card(machine)
