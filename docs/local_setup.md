# Solar Inspect local setup

These instructions start the API, React application, and persistent local MongoDB on Windows PowerShell. The API now requires MongoDB by default; in-memory fallback is permitted only when explicitly enabled for isolated tests or disposable development.

## Prerequisites

- Git and Node.js/npm compatible with Vite 8 (Node 20.19+ or 22.12+).
- Python supported by the pinned/ranged packages in `backend/requirements.txt`; this checkout was exercised on Python 3.14.
- Docker Desktop with its engine running, for the provided local MongoDB service (or an equivalent MongoDB server).
- The three verified model checkpoints and adjacent JSON manifests for actual inference (currently not supplied).

## Backend

From the repository root:

```powershell
Set-Location D:\Solar_Panel_Detection\backend
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

From the repository root, start the persistent MongoDB service:

```powershell
docker compose up -d mongodb
docker compose ps
```

The database files live in the named `solar_inspect_mongo_data` volume and survive container restarts. `docker compose down` stops the service without deleting that volume; do not use `down -v` if you need to retain local records.

Edit `backend/.env` for the local machine. For a local-only prototype, `AUTH_ENABLED=false` is convenient and is already the example value. `MONGO_URI=mongodb://localhost:27017`, `DB_NAME=solar_inspect`, and `ALLOW_IN_MEMORY_DEVELOPMENT=false` select persistent local storage and fail fast if MongoDB cannot connect. Set `ALLOW_IN_MEMORY_DEVELOPMENT=true` only for disposable development; tests set it explicitly. `UPLOAD_DIR=uploads` is relative to the backend process working directory. Keep auth enabled and configure trusted issuer, audience, JWKS URL, algorithms, and project claims for any shared/deployed instance.

Start the API from `backend/`:

```powershell
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/api/health` and `http://127.0.0.1:8000/docs`. Health must show the actual database and authentication mode. `GET /api/models/readiness` requires the configured auth policy and reports each model role.

## Frontend

In a second PowerShell terminal, from the repository root:

```powershell
Set-Location D:\Solar_Panel_Detection
npm ci
npm run dev -- --host 127.0.0.1
```

Open the Vite URL (normally `http://127.0.0.1:5173`). The frontend defaults to `http://localhost:8000/api`; set `VITE_API_BASE_URL` before starting Vite when the API uses another address. The client login screen is not a substitute for API authentication.

## Models and dataset layout

Default model paths are relative to the backend process working directory:

```text
backend/models/
  panel_detection.pt
  panel_detection.json
  rgb_defects.pt
  rgb_defects.json
  thermal_defects.pt
  thermal_defects.json
```

Role-specific paths and settings can be set in `.env`; see `backend/.env.example` and `backend/vision/README.md`. Each manifest should name the exact task, version, ordered class names, image size, preprocessing/color-space, thresholds, and checkpoint SHA-256. Do not copy the current thermal manifest as if it verified an absent checkpoint.

The evaluator expects a real labeled dataset organized according to `backend/evaluation/README.md` and a versioned split file. Keep site, flight, or inspection groups disjoint across training, validation, and final test. The current uploaded PNGs are not training or evaluation data.

## Validation and tests

From the repository root:

```powershell
Set-Location D:\Solar_Panel_Detection\backend
python -m pytest -q -rs
python scripts/validate_models.py
```

Model validation reports missing/invalid roles when checkpoints are not installed. Evaluation is deliberately separate and requires annotated test inputs:

```powershell
python scripts/evaluate_models.py --help
```

The role-specific training entry points are `training/train_panel_detection.py`, `training/train_rgb_defects.py`, and `training/train_thermal_defects.py`. They require real `data.yaml` files and a group-disjoint split manifest; see `backend/training/README.md`. The repository does not include the required dataset, so no training command was run.

From the repository root, frontend checks are:

```powershell
npm run lint
npm run build
```

The backend test suite sets an explicit in-memory test database and isolated temporary upload directory. Synthetic algorithm fixtures verify software contracts; they are not AI accuracy measurements.

## Browser end-to-end test

Install the browser once, then run the full browser workflow:

```powershell
npx playwright install chromium
npm run test:e2e
```

The script starts MongoDB with Compose, launches the API using `backend/.venv`, starts Vite, then runs Chromium through login, project creation, actual multipart transfer of valid RGB and grayscale thermal PNG fixtures, degraded model-unavailable processing, mapping, registration, incomplete report persistence, reload, and a second job-isolation check. The fixtures are synthetic software-test files, never model-accuracy data. Playwright teardown drops its dedicated `solar_inspect_playwright` database and removes its temporary uploads.

For the E2E backend, install `backend/requirements.txt` into `backend/.venv` and ensure Chromium is installed. The test asserts MongoDB reports `CONNECTED` and fails instead of switching to mongomock.

## Troubleshooting

- **`MODEL_UNAVAILABLE`**: install a role-specific checkpoint and matching verified manifest at the configured location, then check readiness. Do not interpret empty detections as healthy panels.
- **MongoDB connection/startup failure**: normal runtime now fails fast instead of switching to volatile storage. Start the Compose service, confirm it is healthy, and restart the API. Set `ALLOW_IN_MEMORY_DEVELOPMENT=true` only when volatile storage is intended.
- **401/403 responses**: use the intended local `AUTH_ENABLED=false` configuration only on a private development machine, or supply a valid trusted OIDC bearer token with project access.
- **Upload rejects a file**: API checks actual decoded image format, 50 MiB default size limit, and image validity. Browser extension selection is only a convenience, not validation.
- **Frontend cannot reach the API**: verify `VITE_API_BASE_URL`, API host/port, and configured CORS origins.
- **Missing `uvicorn`**: activate the project virtual environment and install all of `backend/requirements.txt`; do not rely on globally installed packages.

## Runtime mode meanings

1. **Actual AI mode:** all intended roles report ready from verified weights/manifests and image inference succeeds.
2. **Software integration mode:** tests use synthetic fixtures to verify API/vision handoffs. Those outputs are marked test-only and do not measure accuracy.
3. **Unavailable model mode:** one or more roles have no usable artifact; affected inspection results stay incomplete/unavailable.

Actual AI mode remains unavailable until verified checkpoints are supplied. Browser software tests may run all roles as unavailable and must preserve empty/unavailable status instead of reporting healthy findings.
