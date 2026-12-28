"""Functional, performance and privacy tests for POST /recognize (README 9.2).

A fake classifier with a fixed prediction is injected, and test images are generated in memory:
these tests check the pipeline, not recognition accuracy, which training/ measures.
"""
import io
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from PIL import Image

from backend.deps import get_classifier
from tests.conftest import FakeClassifier, jpeg, noisy_jpeg, post_photo

MAX_BYTES = 5 * 1024 * 1024


# --- functional (FR2 to FR10, FR12) ---

def test_confident_known_class_returns_machine_card(client, use):
    use("lat_pulldown", 0.91)
    r = post_photo(client, jpeg())
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "recognized" and body["confidence"] == 0.91
    card = body["machine"]
    assert card["name"] == "Lat Pulldown Machine"
    assert card["muscles"]["primary"] == ["Lats"]
    assert len(card["technique"]) >= 1 and len(card["setup"]) >= 1
    assert card["safety"] and card["notice"].startswith("General guidance")
    assert card["sets_and_reps"] == {"sets": [3, 3], "reps": [10, 12]}
    assert card["sources"]
    assert "kg" not in str(card).lower()            # FR10: no weight recommendation
    # the card has the same fields here as from GET /machines/{class_label}, empty ones as null or []
    assert card == client.get("/machines/lat_pulldown").json()
    assert card["reference_photo"] is None and card["media"] == []


def test_low_confidence_returns_unknown(client, use):
    use("lat_pulldown", 0.42)
    body = post_photo(client, jpeg()).json()
    assert body["status"] == "unknown" and body["reason"] == "low_confidence"
    assert body["top_guess"] == "lat_pulldown" and "machine" not in body


def test_confidence_exactly_at_threshold_is_answered(client, use, settings):
    use("lat_pulldown", settings.confidence_threshold)
    assert post_photo(client, jpeg()).json()["status"] == "recognized"


def test_confident_but_no_guidance_entry_returns_unknown(client, use):
    use("leg_press", 0.95)                             # class exists in the model, not in the knowledge base
    body = post_photo(client, jpeg()).json()
    assert body["status"] == "unknown" and body["reason"] == "no_guidance_entry"


def test_default_untrained_model_answers_unknown(client):
    body = post_photo(client, jpeg()).json()
    assert body["status"] == "unknown"


def test_png_is_accepted(client, use):
    use("lat_pulldown", 0.91)
    buf = io.BytesIO()
    Image.new("RGBA", (300, 500), (10, 20, 30, 255)).save(buf, "PNG")
    assert post_photo(client, buf.getvalue(), "photo.png", "image/png").json()["status"] == "recognized"


def test_exif_rotation_is_applied(client, app):
    """A phone stores a portrait photo as landscape pixels plus an EXIF rotation tag; the model must see it upright."""
    fake = FakeClassifier("lat_pulldown", 0.91)
    app.dependency_overrides[get_classifier] = lambda: fake
    exif = Image.Exif()
    exif[0x0112] = 6                                   # rotate 90 degrees clockwise when displayed
    buf = io.BytesIO()
    Image.new("RGB", (400, 300)).save(buf, "JPEG", exif=exif)
    assert post_photo(client, buf.getvalue()).status_code == 200
    assert fake.seen_size == (300, 400)


@pytest.mark.parametrize("data,name,ctype,code", [
    (b"", "empty.jpg", "image/jpeg", 400),
    (b"this is not an image", "notes.txt", "text/plain", 415),
    (b"GIF89a" + b"\x00" * 100, "fake.gif", "image/gif", 415),
], ids=["empty-file", "text-file", "gif-header"])
def test_invalid_input_is_rejected(client, use, data, name, ctype, code):
    use("lat_pulldown", 0.91)
    assert post_photo(client, data, name, ctype).status_code == code


def test_real_gif_is_rejected(client, use):
    use("lat_pulldown", 0.91)
    buf = io.BytesIO()
    Image.new("RGB", (50, 50)).save(buf, "GIF")
    r = post_photo(client, buf.getvalue(), "a.gif", "image/gif")
    assert r.status_code == 415 and r.json()["detail"] == "unsupported_format"


def test_truncated_jpeg_is_rejected(client, use):
    use("lat_pulldown", 0.91)
    data = jpeg()
    assert post_photo(client, data[: len(data) // 2]).status_code == 415


def test_oversized_file_is_rejected(client, use):
    use("lat_pulldown", 0.91)
    assert post_photo(client, b"\xff\xd8" + b"0" * MAX_BYTES).status_code == 413


def test_huge_upload_is_refused_before_reading(client, use):
    use("lat_pulldown", 0.91)
    r = post_photo(client, b"\xff\xd8" + b"0" * (MAX_BYTES + 200_000))
    assert r.status_code == 413 and r.json()["detail"] == "file_too_large"


def test_missing_photo_field_is_rejected(client):
    assert client.post("/recognize", data={"other": "x"}).status_code == 422


# --- privacy (NFR4) ---

def test_uploaded_photo_is_not_written_to_disk(client, use):
    use("lat_pulldown", 0.91)
    root = Path(__file__).resolve().parents[1]
    skip = {".venv", "__pycache__", ".pytest_cache", ".git"}
    snapshot = lambda: {p for p in root.rglob("*") if not skip & set(p.parts)}
    before = snapshot()
    post_photo(client, noisy_jpeg())                    # over 1 MB, the size where uploads used to go to a temp file
    assert snapshot() == before


def test_large_upload_stays_in_memory(client, use, monkeypatch):
    """Starlette spools uploads above its limit to a temporary file; the app raises that limit above 5 MB."""
    import tempfile
    calls = []
    real = tempfile.SpooledTemporaryFile

    class Watch(real):
        def rollover(self):
            calls.append("rollover")
            super().rollover()

    monkeypatch.setattr("starlette.datastructures.SpooledTemporaryFile", Watch, raising=False)
    monkeypatch.setattr("starlette.formparsers.SpooledTemporaryFile", Watch)
    use("lat_pulldown", 0.91)
    data = noisy_jpeg()
    assert len(data) > 1024 * 1024
    assert post_photo(client, data).status_code == 200
    assert calls == []


# --- performance (NFR1, NFR5); local in-process timing, no network ---

def test_latency_50_requests(client, use):
    use("lat_pulldown", 0.91)
    data, times = jpeg(), []
    for _ in range(50):
        t0 = time.perf_counter()
        assert post_photo(client, data).status_code == 200
        times.append((time.perf_counter() - t0) * 1000)
    p90 = statistics.quantiles(times, n=10)[8]
    print(f"\nlatency over 50 requests: median {statistics.median(times):.1f} ms, p90 {p90:.1f} ms")
    assert p90 < 5000


def test_ten_parallel_requests(client, use):
    use("lat_pulldown", 0.91)
    data = jpeg()
    with ThreadPoolExecutor(max_workers=10) as pool:
        codes = list(pool.map(lambda _: post_photo(client, data).status_code, range(10)))
    assert codes == [200] * 10


# --- uploads without Content-Length, as phone apps often send them ---

def _chunked_multipart(data: bytes, chunk=256 * 1024):
    boundary = "equipscanboundary"
    head = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"p.jpg\"\r\n"
            f"Content-Type: image/jpeg\r\n\r\n").encode()
    body = head + data + f"\r\n--{boundary}--\r\n".encode()

    def gen():                     # a generator body makes the client send it chunked, with no Content-Length
        for i in range(0, len(body), chunk):
            yield body[i:i + chunk]

    return gen(), {"Content-Type": f"multipart/form-data; boundary={boundary}"}


def test_chunked_upload_is_accepted(client, use):
    use("lat_pulldown", 0.91)
    body, headers = _chunked_multipart(noisy_jpeg())
    r = client.post("/recognize", content=body, headers=headers)
    assert r.status_code == 200 and r.json()["status"] == "recognized"


def test_chunked_oversized_upload_is_refused(client, use):
    use("lat_pulldown", 0.91)
    body, headers = _chunked_multipart(b"\xff\xd8" + b"0" * (MAX_BYTES + 500_000))
    r = client.post("/recognize", content=body, headers=headers)
    assert r.status_code == 413 and r.json()["detail"] == "file_too_large"
