"""Shared fixtures: every test gets its own app with a fresh SQLite file, so tests never touch data/equipscan.db."""
import copy
import io
import os

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import sessionmaker

from backend.app import create_app
from backend.classifier import Prediction
from backend.config import Settings
from backend.database import make_engine
from backend.deps import get_classifier
from backend.models import AdminUser, Base
from backend.security import hash_password

ADMIN = ("admin", "correct-horse-battery")

MACHINE = {
    "name": "Leg Press",
    "class_label": "leg_press",
    "reference_photo": "media/leg_press.jpg",
    "muscles": {"primary": ["Quadriceps"], "secondary": ["Glutes", "Hamstrings"]},
    "setup": ["Set the back rest so your knees bend to about ninety degrees."],
    "technique": ["Push the platform away through your heels.", "Lower it slowly without locking your knees."],
    "safety": ["Do not lock your knees at the top."],
    "sets_and_reps": {"sets": [2, 3], "reps": [10, 15]},
    "media": [{"type": "image", "path": "media/leg_press_step1.jpg", "licence": "CC BY 4.0"}],
    "sources": ["Test source, not real guidance"],
}


class FakeClassifier:
    model_name = "fake"

    def __init__(self, label, confidence):
        self.label, self.confidence = label, confidence

    def predict(self, image):
        assert image.mode == "RGB"            # preprocessing reached the model; the model resizes on its own
        self.seen_size = image.size
        return Prediction(self.label, self.confidence)


@pytest.fixture
def settings(tmp_path):
    return Settings(database_url=f"sqlite:///{tmp_path / 'test.db'}", secret_key="test-secret", token_minutes=5)


@pytest.fixture
def app(settings):
    engine = make_engine(settings.database_url)
    Base.metadata.create_all(engine)
    with sessionmaker(engine)() as db:
        db.add(AdminUser(username=ADMIN[0], password_hash=hash_password(ADMIN[1])))
        db.commit()
    engine.dispose()
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app) as c:            # the context runs startup: tables, seed, classifier
        yield c


@pytest.fixture
def use(app):
    """use("leg_press", 0.9) makes the model return that prediction."""
    def _use(label, confidence):
        app.dependency_overrides[get_classifier] = lambda: FakeClassifier(label, confidence)
    return _use


@pytest.fixture
def auth(client):
    r = client.post("/admin/login", data={"username": ADMIN[0], "password": ADMIN[1]})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def machine():
    return copy.deepcopy(MACHINE)


def jpeg(w=1280, h=960, color=(90, 90, 90)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (w, h), color).save(buf, "JPEG", quality=85)
    return buf.getvalue()


def noisy_jpeg(w=1500, h=1500) -> bytes:
    """Random pixels do not compress, so this JPEG is several megabytes, like a phone photo."""
    buf = io.BytesIO()
    Image.frombytes("RGB", (w, h), os.urandom(w * h * 3)).save(buf, "JPEG", quality=95)
    return buf.getvalue()


def post_photo(client, data, name="photo.jpg", ctype="image/jpeg"):
    return client.post("/recognize", files={"photo": (name, data, ctype)})
