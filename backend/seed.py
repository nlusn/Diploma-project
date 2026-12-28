"""Fill the knowledge base from seed.json (risk R9: a host may reset its disk).

The seed is loaded only into an empty database, so entries edited in the admin panel survive a restart (FR13).
`python -m backend.manage seed --reset` replaces everything with the seed.
"""
import json
from pathlib import Path

from sqlalchemy.orm import Session

from backend import crud
from backend.schemas import MachineIn


def load(path: Path) -> list[MachineIn]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [MachineIn.model_validate(m) for m in data["machines"]]


def seed_if_empty(db: Session, path: Path) -> int:
    if crud.count(db):
        return 0
    return _insert(db, path)


def reset(db: Session, path: Path) -> int:
    for machine in crud.list_machines(db):
        db.delete(machine)                 # through the ORM, so steps, muscles links and sources go with it
    db.flush()
    return _insert(db, path)


def _insert(db: Session, path: Path) -> int:
    machines = load(path)
    for m in machines:
        crud.save(db, m)
    db.commit()
    return len(machines)
