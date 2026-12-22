"""Photo validation and preprocessing, in memory only: the photo is never written to disk (NFR4)."""
import io

from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG"}


def preprocess(raw: bytes) -> Image.Image:
    try:
        img = Image.open(io.BytesIO(raw))
        if img.format not in ALLOWED_FORMATS:
            raise HTTPException(status_code=415, detail="unsupported_format")
        return img.convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=415, detail="invalid_image")
