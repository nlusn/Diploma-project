"""Photo validation and preprocessing, in memory only: the photo is never written to disk (NFR4).

Resizing is left to the classifier's own transform, the one used in the evaluation. A separate resize here
changed 4 of 216 test answers compared with training/results (found in the first test with the real model).
"""
import io

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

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
        # phone photos are often stored sideways with an EXIF rotation tag
        return ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(status_code=415, detail="invalid_image")
