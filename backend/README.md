# backend

FastAPI service that classifies a gym machine photo and returns usage guidance, plus the admin API for the
admin web panel. Owner: Sagi. See README sections 5.2, 6, 7.3 to 7.5 and 9.2.

## Setup (NFR6)

From the repository root, with Python 3.13:

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
export EQUIPSCAN_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
.venv/bin/python -m backend.manage seed                  # fill the database from seed.json
.venv/bin/python -m backend.manage create-admin admin    # asks for a password, 10 to 72 bytes
.venv/bin/uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

- API documentation: http://localhost:8000/docs (Swagger UI; the Authorize button logs in to the admin API).
- Phone test page: http://<computer IP>:8000/ from a phone on the same Wi-Fi.
- Tests: `.venv/bin/python -m pytest` from the repository root.

The database is created on first start, and the seed is loaded only into an empty database, so edits made in
the admin panel survive restarts. `python -m backend.manage seed --reset` replaces all entries with the seed.

### The trained model

Without a model the service runs a placeholder that answers "unknown" to every photo. To use the trained
YOLO model, install torch and ultralytics as in `training/README.md`, then:

```bash
export EQUIPSCAN_MODEL=~/equipscan-data/runs/yolo_seed2/weights/best.pt
```

Checked over HTTP with `yolo_seed2` on the 216 test photos: every prediction and confidence equals the offline
evaluation in `training/results/yolo_seed2.json` (accuracy 0.940; at the 0.7 threshold 94.4% answered, 96.6%
of those correct), with a median response time of 13 ms including the model on the laptop CPU.

The model's class labels must match `class_label` of the machine entries. A confident prediction for a class
with no entry is answered as "unknown" with the reason `no_guidance_entry`.

### Settings

| Variable | Default | Meaning |
|---|---|---|
| `EQUIPSCAN_SECRET_KEY` | random per start | Signs admin tokens. Set it on a real host, or logins end at every restart |
| `EQUIPSCAN_DATABASE_URL` | `sqlite:///data/equipscan.db` | Any SQLAlchemy URL; PostgreSQL works without code changes |
| `EQUIPSCAN_MODEL` | none | Path to the trained `best.pt` |
| `EQUIPSCAN_THRESHOLD` | `0.70` | Confidence threshold for "unknown"; to be chosen on validation data (README 9.1) |
| `EQUIPSCAN_MAX_UPLOAD_BYTES` | `5242880` | Largest accepted photo |
| `EQUIPSCAN_TOKEN_MINUTES` | `60` | Admin token lifetime |
| `EQUIPSCAN_CORS_ORIGINS` | none | Comma-separated origins allowed to call the API from a browser, e.g. the admin panel |
| `EQUIPSCAN_SEED` | `backend/seed.json` | Seed file |
| `EQUIPSCAN_ADMIN_PASSWORD` | none | Password for `create-admin` without a prompt |
| `EQUIPSCAN_DEMO_PHOTOS` | none | Folder of sample photos, one subfolder per class; turns on `/demo/samples` (see `demo/`) |

## API contract

All bodies are JSON unless stated. Errors are `{"detail": "<code>"}`; validation errors (422) use FastAPI's
standard list format. The full schema is at `/openapi.json`.

### For the mobile app

| Method and path | Request | Response |
|---|---|---|
| `POST /recognize` | multipart form, field `photo`: JPEG or PNG, at most 5 MB | `RecognizeResult` |
| `GET /machines` | | list of `{id, name, class_label, reference_photo}` |
| `GET /machines/{class_label}` | | `MachineCard`, or 404 `machine_not_found` |
| `GET /health` | | `{status, model, threshold, machines}` |

`RecognizeResult`:

```json
{"status": "recognized", "confidence": 0.91, "elapsed_ms": 14.2, "machine": { "...": "MachineCard" }}
{"status": "unknown", "confidence": 0.42, "elapsed_ms": 12.9, "top_guess": "leg_press", "reason": "low_confidence"}
{"status": "unknown", "confidence": 0.95, "elapsed_ms": 13.1, "top_guess": "leg_press", "reason": "no_guidance_entry"}
```

Errors from `/recognize`, for the messages in FR12:

| Code | `detail` | Meaning |
|---|---|---|
| 400 | `empty_file` | The photo has no bytes |
| 413 | `file_too_large`, `image_too_large` | Over 5 MB, or over 40 megapixels |
| 415 | `unsupported_format`, `invalid_image` | Not JPEG or PNG, or a damaged file |
| 422 | | No `photo` field |

`MachineCard`:

```json
{
  "id": 1,
  "name": "Lat Pulldown Machine",
  "class_label": "lat_pulldown",
  "reference_photo": null,
  "muscles": {"primary": ["Lats"], "secondary": ["Biceps", "Rear delts"]},
  "setup": ["Set the thigh pad so your legs are locked in snugly."],
  "technique": ["Grip the bar a little wider than your shoulders."],
  "safety": ["Avoid leaning far back or pulling the bar behind your neck."],
  "sets_and_reps": {"sets": [3, 3], "reps": [10, 12]},
  "duration_minutes": null,
  "media": [{"type": "image", "path": "media/lat_pulldown_1.jpg", "licence": "CC BY 4.0"}],
  "sources": ["..."],
  "notice": "General guidance only. This is not medical advice."
}
```

### For the admin panel (FR13, FR14)

| Method and path | Request | Response |
|---|---|---|
| `POST /admin/login` | form fields `username`, `password` | `{access_token, token_type: "bearer", expires_in}`, or 401 `wrong_credentials` |
| `GET /admin/machines` | | list of `MachineCard` |
| `POST /admin/machines` | `MachineIn` | 201 `MachineCard`, or 409 `class_label_exists` |
| `GET /admin/machines/{id}` | | `MachineCard`, or 404 |
| `PUT /admin/machines/{id}` | `MachineIn`, the whole entry | `MachineCard`, 404 or 409 |
| `DELETE /admin/machines/{id}` | | 204, or 404 |

Every `/admin/machines` request needs `Authorization: Bearer <access_token>`, or it gets 401
(`not_authenticated`, `invalid_token` or `token_expired`). Changes are visible to the app on the next request.

`MachineIn` is a `MachineCard` without `id` and `notice`. A strength machine has `sets_and_reps`; a cardio
machine such as the treadmill has `duration_minutes: [min, max]` instead. Exactly one of the two is given. It is rejected with 422 when it breaks a content rule:
no primary muscle (FR6), no technique step (FR7), no safety point (FR9), a weight such as "20 kg" in the text
or both or neither of `sets_and_reps` and `duration_minutes` (FR10), a media item without a licence (FR11), no source (NFR7), a sets or reps range with min above max, a
`class_label` other than lowercase letters, digits and `_`, or an unknown field.

## Files

```
app.py          app factory, upload size limit, CORS, /health and the phone page
config.py       settings from environment variables
database.py     SQLAlchemy engine; SQLite foreign keys switched on
models.py       tables, README 7.5, plus duration_range for cardio machines and admin_user
schemas.py      request and response shapes and the content rules
crud.py         reading and writing machine entries
seed.py         loads seed.json into an empty database
security.py     password hashing and admin tokens
imaging.py      photo checks and preprocessing, in memory only (NFR4)
classifier.py   placeholder and YOLO classifier
manage.py       command line: seed, create-admin
routers/        /recognize, /machines, /admin, and /demo/samples for demonstrations
static/         web version of the app for demos and phone tests, following the Figma prototype
```

## Known gaps

- `seed.json` has one entry, copied from the Figma prototype and not yet checked against sources (NFR7).
  Entries for the trained model's classes are content work, README 9.3.
- The trained model knows the 6 classes of the public baseline dataset, not the planned list of about 12.
- `reference_photo` and media `path` are stored as text; uploading media files through the API is not built.
- Login attempts are not rate-limited. Put the service behind a reverse proxy with a limit before it is public.
