"""Classifier interface. Every classifier has model_name and predict(image) -> Prediction."""
import threading
from dataclasses import dataclass

from PIL import Image


@dataclass
class Prediction:
    class_label: str
    confidence: float


class NotTrainedClassifier:
    """Used when no trained model is configured: it never claims a machine, so the API answers 'unknown'."""

    model_name = "not-trained (placeholder)"

    def predict(self, image: Image.Image) -> Prediction:
        return Prediction(class_label="none", confidence=0.0)


class YoloClassifier:
    """Trained YOLO classification model from training/ (DIP-24)."""

    def __init__(self, weights: str):
        from ultralytics import YOLO      # imported here so the API also runs without ultralytics installed
        self._model = YOLO(weights)
        self._lock = threading.Lock()     # Ultralytics predictors are not thread-safe; requests run in threads
        self.model_name = f"yolo-cls ({weights})"

    def predict(self, image: Image.Image) -> Prediction:
        with self._lock:
            r = self._model.predict(image, imgsz=224, device="cpu", verbose=False)[0]
        return Prediction(class_label=r.names[int(r.probs.top1)], confidence=float(r.probs.top1conf))


def load_classifier(weights: str | None):
    """The trained model when EQUIPSCAN_MODEL points to its weights, otherwise the placeholder."""
    return YoloClassifier(weights) if weights else NotTrainedClassifier()
