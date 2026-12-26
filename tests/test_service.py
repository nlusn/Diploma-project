"""Public machine list, health check, seed behaviour and CLI (NFR6: the database is rebuilt from the seed)."""
from fastapi.testclient import TestClient

from backend import manage
from backend.app import create_app
from backend.config import Settings


def test_machine_list_and_card(client):
    machines = client.get("/machines").json()
    assert [m["class_label"] for m in machines] == ["lat_pulldown"]
    card = client.get("/machines/lat_pulldown").json()
    assert card["name"] == "Lat Pulldown Machine" and card["notice"]
    assert client.get("/machines/unknown_thing").status_code == 404


def test_health(client, settings):
    body = client.get("/health").json()
    assert body == {"status": "ok", "model": "not-trained (placeholder)",
                    "threshold": settings.confidence_threshold, "machines": 1}


def test_api_docs_are_served(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert {"/recognize", "/machines", "/admin/login", "/admin/machines", "/admin/machines/{machine_id}"} <= set(paths)


def test_seed_does_not_overwrite_admin_edits(tmp_path, machine):
    """An entry added in the admin panel survives a restart (FR13); the seed only fills an empty database."""
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'db.sqlite'}", secret_key="k")
    with TestClient(create_app(settings)) as c:
        assert len(c.get("/machines").json()) == 1
    from sqlalchemy.orm import sessionmaker

    from backend import crud
    from backend.database import make_engine
    from backend.schemas import MachineIn
    with sessionmaker(make_engine(settings.database_url))() as db:
        crud.save(db, MachineIn.model_validate(machine))
        db.commit()
    with TestClient(create_app(settings)) as c:          # restart
        assert len(c.get("/machines").json()) == 2


def test_cli_seed_and_admin(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("EQUIPSCAN_DATABASE_URL", f"sqlite:///{tmp_path / 'cli.db'}")
    monkeypatch.setenv("EQUIPSCAN_SECRET_KEY", "k")
    monkeypatch.setenv("EQUIPSCAN_ADMIN_PASSWORD", "a-long-enough-password")
    manage.main(["seed"])
    manage.main(["seed"])
    manage.main(["seed", "--reset"])
    manage.main(["create-admin", "kuat"])
    out = capsys.readouterr().out
    assert "Loaded 1 machine entries." in out and "nothing loaded" in out and "'kuat' is ready" in out
    with TestClient(create_app()) as c:
        r = c.post("/admin/login", data={"username": "kuat", "password": "a-long-enough-password"})
        assert r.status_code == 200


def test_cors_allows_only_configured_origins(tmp_path):
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'c.db'}", secret_key="k",
                        cors_origins=("http://localhost:5173",))
    with TestClient(create_app(settings)) as c:
        ok = c.options("/admin/machines", headers={"Origin": "http://localhost:5173",
                                                   "Access-Control-Request-Method": "GET"})
        bad = c.options("/admin/machines", headers={"Origin": "http://evil.example",
                                                    "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert "access-control-allow-origin" not in bad.headers


def test_demo_samples_only_when_configured(client):
    assert client.get("/demo/samples").status_code == 404


def test_demo_samples(tmp_path):
    from PIL import Image
    photos = tmp_path / "photos"
    for cls in ("leg_press", "treadmill"):
        (photos / cls).mkdir(parents=True)
        for i in range(3):
            Image.new("RGB", (64, 64)).save(photos / cls / f"{i}.jpg")
    (tmp_path / "secret.txt").write_text("not for the demo")
    settings = Settings(database_url=f"sqlite:///{tmp_path / 'd.db'}", secret_key="k", demo_photos=photos)
    with TestClient(create_app(settings)) as c:
        samples = c.get("/demo/samples").json()
        assert [s["id"] for s in samples] == ["leg_press_1", "leg_press_2", "treadmill_1", "treadmill_2",
                                              "not_a_machine"]
        assert c.get("/demo/samples/leg_press_1").headers["content-type"] == "image/jpeg"
        assert c.get("/demo/samples/not_a_machine").status_code == 200
        assert c.get("/demo/samples/..%2Fsecret.txt").status_code == 404
        assert c.get("/demo/samples/leg_press_9").status_code == 404


def test_demo_seed_is_valid():
    """Every demo entry passes the content rules, and covers the classes of the trained baseline model."""
    import json
    from pathlib import Path

    from backend.seed import load
    root = Path(__file__).resolve().parents[1]
    labels = {m.class_label for m in load(root / "demo" / "demo_seed.json")}
    classes = json.loads((root / "training" / "results" / "yolo_seed2.json").read_text())["classes"]
    assert set(classes) <= labels
