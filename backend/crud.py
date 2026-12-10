"""Reading and writing machine entries. Shared by the API, the seed script and the tests."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import (DurationRange, Machine, MachineMuscle, Media, Muscle, RepsRange, SafetyPoint, Source,
                            Step)
from backend.schemas import NOTICE, MachineCard, MachineIn, MachineSummary


def count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Machine))


def list_machines(db: Session) -> list[Machine]:
    return list(db.scalars(select(Machine).order_by(Machine.name)))


def get_by_label(db: Session, class_label: str) -> Machine | None:
    return db.scalar(select(Machine).where(Machine.class_label == class_label))


def _muscle(db: Session, name: str) -> Muscle:
    m = db.scalar(select(Muscle).where(func.lower(Muscle.name) == name.lower()))
    if m is None:
        m = Muscle(name=name)
        db.add(m)
        db.flush()
    return m


def save(db: Session, data: MachineIn, machine: Machine | None = None) -> Machine:
    """Create a machine, or replace every field of an existing one. The caller commits."""
    if machine is None:
        machine = Machine()
        db.add(machine)
    else:
        # drop the old children first: re-adding the same muscle in one flush would clash on the primary key
        for rel in (machine.muscles, machine.steps, machine.safety_points, machine.media, machine.sources):
            rel.clear()
        machine.reps_range = None
        machine.duration_range = None
        db.flush()
    machine.name = data.name
    machine.class_label = data.class_label
    machine.reference_photo = data.reference_photo
    machine.muscles = [MachineMuscle(muscle=_muscle(db, n), role=role)
                       for role in ("primary", "secondary") for n in getattr(data.muscles, role)]
    steps = [("setup", t) for t in data.setup] + [("technique", t) for t in data.technique]
    machine.steps = [Step(position=i, kind=k, text=t) for i, (k, t) in enumerate(steps, start=1)]
    machine.safety_points = [SafetyPoint(position=i, text=t) for i, t in enumerate(data.safety, start=1)]
    if data.sets_and_reps:
        (s_min, s_max), (r_min, r_max) = data.sets_and_reps.sets, data.sets_and_reps.reps
        machine.reps_range = RepsRange(sets_min=s_min, sets_max=s_max, reps_min=r_min, reps_max=r_max)
    else:
        machine.duration_range = DurationRange(minutes_min=data.duration_minutes[0],
                                               minutes_max=data.duration_minutes[1])
    machine.media = [Media(position=i, type=m.type, path=m.path, licence=m.licence)
                     for i, m in enumerate(data.media, start=1)]
    machine.sources = [Source(position=i, citation=c) for i, c in enumerate(data.sources, start=1)]
    db.flush()
    return machine


def card(machine: Machine) -> MachineCard:
    r, d = machine.reps_range, machine.duration_range
    return MachineCard(
        id=machine.id,
        name=machine.name,
        class_label=machine.class_label,
        reference_photo=machine.reference_photo,
        muscles={role: [mm.muscle.name for mm in machine.muscles if mm.role == role]
                 for role in ("primary", "secondary")},
        setup=[s.text for s in machine.steps if s.kind == "setup"],
        technique=[s.text for s in machine.steps if s.kind == "technique"],
        safety=[s.text for s in machine.safety_points],
        sets_and_reps={"sets": (r.sets_min, r.sets_max), "reps": (r.reps_min, r.reps_max)} if r else None,
        duration_minutes=(d.minutes_min, d.minutes_max) if d else None,
        media=[{"type": m.type, "path": m.path, "licence": m.licence} for m in machine.media],
        sources=[s.citation for s in machine.sources],
        notice=NOTICE,                    # set explicitly so /recognize, which leaves out unset fields, keeps it
    )


def summary(machine: Machine) -> MachineSummary:
    return MachineSummary(id=machine.id, name=machine.name, class_label=machine.class_label,
                          reference_photo=machine.reference_photo)
