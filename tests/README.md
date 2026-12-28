# tests

Automated backend tests, README section 9.2. Run from the repository root:

```bash
.venv/bin/python -m pytest
```

- `test_recognize.py`: `POST /recognize` with valid, empty, damaged, oversized and wrong-format photos;
  the threshold; privacy (NFR4: photos stay in memory); 50-request latency (NFR1) and 10 parallel requests (NFR5).
- `test_admin.py`: admin login and tokens (FR14), creating, editing and deleting entries (FR13), and the
  content rules for entries (FR6 to FR11, NFR7).
- `test_service.py`: the public machine list, `/health`, the seed and the command line (NFR6), and CORS.

Each test uses its own temporary database and a fake classifier, so the tests need neither the trained model
nor `data/equipscan.db`. Integration tests of the mobile app and the admin panel against a running backend are
Kuat's part and come with the apps.
