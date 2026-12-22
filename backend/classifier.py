"""Classifier interface. Every classifier has model_name and predict(image) -> Prediction."""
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


def load_classifier(weights: str | None):
    """Only the placeholder for now; the trained model comes in the next commit."""
    return NotTrainedClassifier()
