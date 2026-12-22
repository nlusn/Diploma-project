"""Photo validation and preprocessing, in memory only: the photo is never written to disk (NFR4)."""
import io

from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG"}
MAX_PIXELS = 40_000_000              # larger images are refused before decoding (decompression bombs)


def preprocess(raw: bytes) -> Image.Image:
    try:
        img = Image.open(io.BytesIO(raw))
        if img.format not in ALLOWED_FORMATS:
            raise HTTPException(status_code=415, detail="unsupported_format")
        if img.width * img.height > MAX_PIXELS:
            raise HTTPException(status_code=413, detail="image_too_large")
        img.verify()                              # detects truncated or corrupt files
        img = Image.open(io.BytesIO(raw))         # verify() leaves the image unusable, so reopen
        # verify() does not decode JPEG pixel data, so a truncated JPEG only fails here (found in test run 1)
        return img.convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(status_code=415, detail="invalid_image")
