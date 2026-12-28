"""Sample photos for demonstrations without a phone: only mounted when EQUIPSCAN_DEMO_PHOTOS is set.

The folder holds one subfolder per class, like the test split in training/. Photos are served by index, never by a
path from the request. A plain generated image stands for a photo of something that is not a gym machine.
"""
import io
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, Response
from PIL import Image

PER_CLASS = 2
NOT_A_MACHINE = "not_a_machine"


def make_router(folder: Path) -> APIRouter:
    samples: dict[str, tuple[str, Path | None]] = {}
    for cls in sorted(p for p in folder.iterdir() if p.is_dir()):
        photos = sorted(p for p in cls.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        for i, photo in enumerate(photos[:PER_CLASS], start=1):
            samples[f"{cls.name}_{i}"] = (f'{cls.name.replace("_", " ").capitalize()} {i}', photo)
    samples[NOT_A_MACHINE] = ("Not a machine (plain image)", None)

    router = APIRouter(prefix="/demo", include_in_schema=False)

    @router.get("/samples")
    def list_samples():
        return [{"id": sid, "label": label} for sid, (label, _) in samples.items()]

    @router.get("/samples/{sample_id}")
    def get_sample(sample_id: str):
        if sample_id not in samples:
            raise HTTPException(status_code=404, detail="sample_not_found")
        photo = samples[sample_id][1]
        if photo is None:
            buf = io.BytesIO()
            Image.new("RGB", (640, 480), (128, 128, 128)).save(buf, "JPEG")
            return Response(buf.getvalue(), media_type="image/jpeg")
        return FileResponse(photo)

    return router
