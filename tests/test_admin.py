"""Admin API tests: login (FR14), machine entries (FR13) and the content rules (FR6 to FR11, NFR7)."""
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from tests.conftest import ADMIN, jpeg, post_photo

# --- login (FR14) ---


@pytest.mark.parametrize("username,password", [(ADMIN[0], "wrong-password"), ("nobody", ADMIN[1]),
                                               (ADMIN[0], "x" * 100)], ids=["wrong-password", "unknown-user",
                                                                            "too-long"])
def test_wrong_login_is_rejected(client, username, password):
    r = client.post("/admin/login", data={"username": username, "password": password})
    assert r.status_code == 401 and r.json()["detail"] == "wrong_credentials"


@pytest.mark.parametrize("method,path", [("get", "/admin/machines"), ("post", "/admin/machines"),
                                         ("get", "/admin/machines/1"), ("put", "/admin/machines/1"),
                                         ("delete", "/admin/machines/1")])
def test_admin_endpoints_need_a_token(client, method, path):
    r = client.request(method, path)
    assert r.status_code == 401 and r.headers["www-authenticate"] == "Bearer"


def test_forged_token_is_rejected(client):
    token = jwt.encode({"sub": ADMIN[0], "exp": datetime.now(UTC) + timedelta(minutes=5)}, "other-key", "HS256")
    r = client.get("/admin/machines", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401 and r.json()["detail"] == "invalid_token"


def test_expired_token_is_rejected(client, settings):
    token = jwt.encode({"sub": ADMIN[0], "exp": datetime.now(UTC) - timedelta(seconds=1)},
                       settings.secret_key, "HS256")
    r = client.get("/admin/machines", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401 and r.json()["detail"] == "token_expired"


def test_token_without_expiry_is_rejected(client, settings):
    token = jwt.encode({"sub": ADMIN[0]}, settings.secret_key, "HS256")
    assert client.get("/admin/machines", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_unsigned_token_is_rejected(client):
    token = jwt.encode({"sub": ADMIN[0], "exp": datetime.now(UTC) + timedelta(minutes=5)}, None, "none")
    assert client.get("/admin/machines", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_token_for_deleted_account_is_rejected(client, settings):
    token = jwt.encode({"sub": "ghost", "exp": datetime.now(UTC) + timedelta(minutes=5)},
                       settings.secret_key, "HS256")
    assert client.get("/admin/machines", headers={"Authorization": f"Bearer {token}"}).status_code == 401


# --- machine entries (FR13) ---

def test_create_read_update_delete(client, auth, machine):
    r = client.post("/admin/machines", json=machine, headers=auth)
    assert r.status_code == 201
    created = r.json()
    mid = created["id"]
    assert created["muscles"] == machine["muscles"] and created["media"] == machine["media"]
    assert created["technique"] == machine["technique"] and created["notice"]

    assert client.get(f"/admin/machines/{mid}", headers=auth).json() == created
    assert {m["class_label"] for m in client.get("/admin/machines", headers=auth).json()} == {
        "lat_pulldown", "leg_press"}

    machine["technique"] = ["One new step."]
    machine["muscles"] = {"primary": ["Glutes"], "secondary": ["Quadriceps"]}   # same muscles, roles swapped
    machine["media"] = []
    r = client.put(f"/admin/machines/{mid}", json=machine, headers=auth)
    assert r.status_code == 200
    assert r.json()["technique"] == ["One new step."] and r.json()["media"] == []
    assert r.json()["muscles"] == {"primary": ["Glutes"], "secondary": ["Quadriceps"]}

    assert client.delete(f"/admin/machines/{mid}", headers=auth).status_code == 204
    assert client.get(f"/admin/machines/{mid}", headers=auth).status_code == 404
    assert client.delete(f"/admin/machines/{mid}", headers=auth).status_code == 404


def test_cardio_machine_uses_minutes(client, auth, machine):
    machine.update(class_label="treadmill", name="Treadmill", duration_minutes=[10, 20])
    del machine["sets_and_reps"]
    r = client.post("/admin/machines", json=machine, headers=auth)
    assert r.status_code == 201
    card = client.get("/machines/treadmill").json()
    assert card["duration_minutes"] == [10, 20] and card["sets_and_reps"] is None

    machine.update(sets_and_reps={"sets": [2, 3], "reps": [10, 12]}, duration_minutes=None)   # switch back
    r = client.put(f"/admin/machines/{r.json()['id']}", json=machine, headers=auth)
    assert r.json()["sets_and_reps"] == {"sets": [2, 3], "reps": [10, 12]} and r.json()["duration_minutes"] is None


def test_change_appears_in_the_app_without_restart(client, auth, machine, use):
    use("leg_press", 0.95)
    assert post_photo(client, jpeg()).json()["reason"] == "no_guidance_entry"
    client.post("/admin/machines", json=machine, headers=auth)
    body = post_photo(client, jpeg()).json()
    assert body["status"] == "recognized" and body["machine"]["name"] == "Leg Press"


def test_duplicate_class_label_is_rejected(client, auth, machine):
    assert client.post("/admin/machines", json=machine, headers=auth).status_code == 201
    r = client.post("/admin/machines", json=machine, headers=auth)
    assert r.status_code == 409 and r.json()["detail"] == "class_label_exists"


def test_update_to_an_existing_class_label_is_rejected(client, auth, machine):
    mid = client.post("/admin/machines", json=machine, headers=auth).json()["id"]
    machine["class_label"] = "lat_pulldown"
    assert client.put(f"/admin/machines/{mid}", json=machine, headers=auth).status_code == 409


def test_update_of_missing_entry_is_404(client, auth, machine):
    assert client.put("/admin/machines/999", json=machine, headers=auth).status_code == 404


# --- content rules ---

@pytest.mark.parametrize("change", [
    lambda m: m["muscles"].update(primary=[]),                       # FR6
    lambda m: m.update(technique=[]),                                 # FR7
    lambda m: m.update(safety=[]),                                    # FR9
    lambda m: m.update(sources=[]),                                   # NFR7
    lambda m: m["media"][0].pop("licence"),                           # FR11
    lambda m: m["technique"].append("Start with 20 kg on each side."),  # FR10
    lambda m: m["safety"].append("Never more than 45 lbs."),          # FR10
    lambda m: m.update(sets_and_reps={"sets": [3, 2], "reps": [10, 12]}),
    lambda m: m.update(sets_and_reps={"sets": [0, 2], "reps": [10, 12]}),
    lambda m: m.update(class_label="Leg Press!"),
    lambda m: m.update(duration_minutes=[10, 20]),                    # both sets and reps and minutes
    lambda m: m.pop("sets_and_reps"),                                 # neither
    lambda m: (m.pop("sets_and_reps"), m.update(duration_minutes=[20, 10])),
    lambda m: m["muscles"].update(secondary=["quadriceps"]),          # same muscle in both roles
    lambda m: m.update(weight_kg=20),                                 # unknown fields are refused
    lambda m: m["technique"].append("   "),
], ids=["no-primary-muscle", "no-technique", "no-safety", "no-source", "media-without-licence", "weight-kg",
        "weight-lbs", "sets-min-over-max", "zero-sets", "bad-class-label", "reps-and-minutes", "no-dose",
        "minutes-min-over-max", "repeated-muscle", "extra-field",
        "blank-step"])
def test_invalid_entry_is_rejected(client, auth, machine, change):
    change(machine)
    assert client.post("/admin/machines", json=machine, headers=auth).status_code == 422
