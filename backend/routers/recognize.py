"""POST /recognize: from photo to machine card or "unknown machine" (README 7.4)."""
import time

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend import crud
from backend.config import Settings
from backend.deps import get_classifier, get_db, get_settings
from backend.imaging import preprocess
from backend.schemas import RecognizeResult

router = APIRouter(tags=["app"])

ERRORS = {400: {"description": "empty_file"}, 413: {"description": "file_too_large or image_too_large"},
          415: {"description": "unsupported_format or invalid_image"}}


# a plain def: FastAPI runs it in a worker thread, so a slow model call does not block other requests (NFR5)
# exclude_unset, not exclude_none: fields of the other status are left out, but an empty reference_photo stays null
@router.post("/recognize", response_model=RecognizeResult, response_model_exclude_unset=True, responses=ERRORS)
def recognize(photo: UploadFile = File(..., description="JPEG or PNG, at most 5 MB"),
              classifier=Depends(get_classifier), db: Session = Depends(get_db),
              settings: Settings = Depends(get_settings)) -> RecognizeResult:
    started = time.perf_counter()
    raw = photo.file.read(settings.max_upload_bytes + 1)
    if not raw:
        raise HTTPException(status_code=400, detail="empty_file")
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="file_too_large")
    pred = classifier.predict(preprocess(raw))
    del raw

    def result(**fields) -> RecognizeResult:
        return RecognizeResult(confidence=round(pred.confidence, 4),
                               elapsed_ms=round((time.perf_counter() - started) * 1000, 1), **fields)

    if pred.confidence < settings.confidence_threshold:
        return result(status="unknown", reason="low_confidence", top_guess=pred.class_label)
    machine = crud.get_by_label(db, pred.class_label)
    if machine is None:  # the model is confident, but the knowledge base has no guidance for this class
        return result(status="unknown", reason="no_guidance_entry", top_guess=pred.class_label)
    return result(status="recognized", machine=crud.card(machine))
