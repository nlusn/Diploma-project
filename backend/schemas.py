"""Request and response shapes: the API contract between the backend and the apps (README 7.3).

Validation here enforces the content rules from README 6: at least one primary muscle (FR6), technique steps (FR7),
a safety point (FR9), a sets and reps range with no weight (FR10), a licence on every media item (FR11) and at
least one cited source (NFR7).
"""
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

NOTICE = "General guidance only. This is not medical advice."

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Sentence = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
ClassLabel = Annotated[str, StringConstraints(pattern=r"^[a-z0-9_]{1,64}$")]

# FR10: the app gives no weight recommendation, so guidance text must not name a weight
WEIGHT = re.compile(r"\d\s*(kg|kgs|kilo|kilos|kilograms?|lb|lbs|pounds?)\b", re.IGNORECASE)


class Muscles(BaseModel):
    primary: list[Name] = Field(min_length=1)
    secondary: list[Name] = []

    @model_validator(mode="after")
    def _no_repeats(self):
        names = [n.lower() for n in self.primary + self.secondary]
        if len(names) != len(set(names)):
            raise ValueError("a muscle is listed more than once")
        return self


class SetsAndReps(BaseModel):
    sets: tuple[int, int] = Field(description="[min, max]")
    reps: tuple[int, int] = Field(description="[min, max]")

    @model_validator(mode="after")
    def _ranges(self):
        for what, (lo, hi), top in (("sets", self.sets, 10), ("reps", self.reps, 100)):
            if not 1 <= lo <= hi <= top:
                raise ValueError(f"{what} must be 1 <= min <= max <= {top}")
        return self


class MediaItem(BaseModel):
    type: Literal["image", "animation", "video"]
    path: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    licence: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class MachineIn(BaseModel):
    """A machine entry as the admin panel sends it, and as it is stored in seed.json."""

    model_config = ConfigDict(extra="forbid")

    name: Name
    class_label: ClassLabel
    reference_photo: Annotated[str, StringConstraints(max_length=500)] | None = None
    muscles: Muscles
    setup: list[Sentence] = []
    technique: list[Sentence] = Field(min_length=1)
    safety: list[Sentence] = Field(min_length=1)
    # strength machines give sets and reps, cardio machines such as the treadmill give minutes; exactly one of the two
    sets_and_reps: SetsAndReps | None = None
    duration_minutes: tuple[int, int] | None = Field(None, description="[min, max], for cardio machines")
    media: list[MediaItem] = []
    sources: list[Sentence] = Field(min_length=1)

    @model_validator(mode="after")
    def _one_dose(self):
        if (self.sets_and_reps is None) == (self.duration_minutes is None):
            raise ValueError("give either sets_and_reps or duration_minutes (FR10)")
        if self.duration_minutes and not 1 <= self.duration_minutes[0] <= self.duration_minutes[1] <= 180:
            raise ValueError("duration_minutes must be 1 <= min <= max <= 180")
        return self

    @model_validator(mode="after")
    def _no_weight(self):
        for text in [self.name, *self.setup, *self.technique, *self.safety]:
            if WEIGHT.search(text):
                raise ValueError(f"guidance must not recommend a weight (FR10): {text!r}")
        return self


class MachineCard(MachineIn):
    """A machine entry as the apps receive it."""

    model_config = ConfigDict(extra="ignore")

    id: int
    notice: str = NOTICE


class MachineSummary(BaseModel):
    id: int
    name: str
    class_label: str
    reference_photo: str | None


class RecognizeResult(BaseModel):
    status: Literal["recognized", "unknown"]
    confidence: float
    elapsed_ms: float
    machine: MachineCard | None = Field(None, description="present only when status is recognized")
    top_guess: str | None = Field(None, description="best class when status is unknown")
    reason: Literal["low_confidence", "no_guidance_entry"] | None = None


class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="seconds")


class Health(BaseModel):
    status: Literal["ok"]
    model: str
    threshold: float
    machines: int
