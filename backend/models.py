"""Database tables. They follow the data model in README 7.5, plus ADMIN_USER for the admin login (FR14)."""
from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

CASCADE = "all, delete-orphan"


class Base(DeclarativeBase):
    pass


class Machine(Base):
    __tablename__ = "machine"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    class_label: Mapped[str] = mapped_column(String(64), unique=True)   # the label the model predicts
    reference_photo: Mapped[str | None] = mapped_column(String(500))

    muscles: Mapped[list["MachineMuscle"]] = relationship(cascade=CASCADE, lazy="selectin")
    steps: Mapped[list["Step"]] = relationship(cascade=CASCADE, order_by="Step.position", lazy="selectin")
    safety_points: Mapped[list["SafetyPoint"]] = relationship(cascade=CASCADE, order_by="SafetyPoint.position",
                                                              lazy="selectin")
    reps_range: Mapped["RepsRange | None"] = relationship(cascade=CASCADE, lazy="selectin")
    duration_range: Mapped["DurationRange | None"] = relationship(cascade=CASCADE, lazy="selectin")
    media: Mapped[list["Media"]] = relationship(cascade=CASCADE, order_by="Media.position", lazy="selectin")
    sources: Mapped[list["Source"]] = relationship(cascade=CASCADE, order_by="Source.position", lazy="selectin")


class Muscle(Base):
    __tablename__ = "muscle"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)


class MachineMuscle(Base):
    __tablename__ = "machine_muscle"
    __table_args__ = (CheckConstraint("role IN ('primary', 'secondary')"),)

    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id", ondelete="CASCADE"), primary_key=True)
    muscle_id: Mapped[int] = mapped_column(ForeignKey("muscle.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(16))

    muscle: Mapped[Muscle] = relationship(lazy="joined")


class Step(Base):
    __tablename__ = "step"
    __table_args__ = (CheckConstraint("kind IN ('setup', 'technique')"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id", ondelete="CASCADE"))
    position: Mapped[int]
    kind: Mapped[str] = mapped_column(String(16))
    text: Mapped[str] = mapped_column(Text)


class SafetyPoint(Base):
    __tablename__ = "safety_point"

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id", ondelete="CASCADE"))
    position: Mapped[int]
    text: Mapped[str] = mapped_column(Text)


class RepsRange(Base):
    __tablename__ = "reps_range"

    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id", ondelete="CASCADE"), primary_key=True)
    sets_min: Mapped[int]
    sets_max: Mapped[int]
    reps_min: Mapped[int]
    reps_max: Mapped[int]


class DurationRange(Base):
    """Suggested session length for cardio machines, used instead of REPS_RANGE."""

    __tablename__ = "duration_range"

    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id", ondelete="CASCADE"), primary_key=True)
    minutes_min: Mapped[int]
    minutes_max: Mapped[int]


class Media(Base):
    __tablename__ = "media"
    __table_args__ = (CheckConstraint("type IN ('image', 'animation', 'video')"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id", ondelete="CASCADE"))
    position: Mapped[int]
    type: Mapped[str] = mapped_column(String(16))
    path: Mapped[str] = mapped_column(String(500))
    licence: Mapped[str] = mapped_column(String(200))     # every media item states its licence (FR11, R15)


class Source(Base):
    __tablename__ = "source"

    id: Mapped[int] = mapped_column(primary_key=True)
    machine_id: Mapped[int] = mapped_column(ForeignKey("machine.id", ondelete="CASCADE"))
    position: Mapped[int]
    citation: Mapped[str] = mapped_column(Text)


class AdminUser(Base):
    __tablename__ = "admin_user"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
