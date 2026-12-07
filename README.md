# Solar Inspect

Solar Inspect is a web application for organizing solar-site inspections using drone RGB and thermal images. It supports role-specific image analysis, panel mapping and numbering, RGB/thermal registration, finding association, aggregation and reports.

> **Model status:** the repository does not currently contain deployable panel, RGB-defect or thermal-defect checkpoints. The application reports models as unavailable and does not fabricate detections. The MMDetection Mask R-CNN adapter is integration-ready at the software boundary, but it has not been run with a trained checkpoint or a CUDA/MMDetection runtime. No model accuracy is claimed.

## Features

- React and Vite frontend with a step-by-step inspection workflow.
- FastAPI backend with separate panel, RGB-defect and thermal-defect model roles.
- Persistent MongoDB storage for projects, uploads, analysis jobs, model runs, mappings, registrations, findings and reports.
- Image-level panel numbering, polygon-aware mapping, registration and finding association.
- Explicit degraded/unavailable states when a required model or runtime is missing.
- Versioned polygon and multi-polygon instance geometry, including model/checkpoint provenance.
- Optional lazy MMDetection Mask R-CNN panel provider. MMDetection packages are kept out of the FastAPI requirements.

## Repository layout

```text
backend/                 FastAPI API, MongoDB, inference, mapping and evaluation
backend/training/        Dataset audits and isolated training preparation
backend/training/linux_cuda/  Linux/CUDA Mask R-CNN handoff scaffold
src/                     React application
tests/e2e/               Playwright workflow and image fixtures
docs/                    Architecture, acceptance, model and dataset reports
docker-compose.yml       Persistent local MongoDB service
```

## Requirements

- Python 3.10 or newer for the application backend.
- Node.js 20 or newer and npm.
- Docker Desktop with Compose, or a reachable MongoDB instance.
- Playwright Chromium only when running browser tests.

## Run locally

From the repository root, start MongoDB:

```powershell
docker compose up -d mongodb
docker compose ps
```

Configure and start the backend:

```powershell
cd backend
Copy-Item .env.example .env
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal, from the repository root:

```powershell
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). The API is at [http://localhost:8000](http://localhost:8000), with interactive documentation at [http://localhost:8000/docs](http://localhost:8000/docs). The default API URL is `http://localhost:8000/api`; override it with `VITE_API_BASE_URL` if needed.

MongoDB is required by default. The Compose service stores its data in a named volume. `ALLOW_IN_MEMORY_DEVELOPMENT=true` is only for isolated disposable development or tests; it is not persistent storage.

## Model configuration

Model roles are independent. Configure role-specific checkpoint paths in `backend/.env`:

| Role | Default checkpoint | Framework |
|---|---|---|
| Panel segmentation | `backend/models/panel_detection.pt` | Ultralytics by default; optional MMDetection Mask R-CNN |
| RGB defects | `backend/models/rgb_defects.pt` | Ultralytics |
| Thermal defects | `backend/models/thermal_defects.pt` | Ultralytics |

Checkpoints and manifests are not committed. Keep them in approved artifact storage or the ignored `backend/models/` directory. A checkpoint must match its role and manifest; a panel checkpoint cannot be used as a defect detector.

To select an MMDetection panel checkpoint, set `PANEL_MODEL_FRAMEWORK=mmdetection`, `PANEL_MODEL_PATH`, and `PANEL_MMDET_CONFIG`. The config, checkpoint and JSON sidecar must be under the approved model artifact directory. The adapter requires a `Mask R-CNN ResNet-50 FPN` panel model, the `pv_panel` class mapping, final-fit status, and matching SHA-256 values for both checkpoint and config. See [Phase 13 adapter requirements](docs/phase13_mmdetection_adapter.md) and the [GPU handoff](docs/phase13_gpu_environment_handoff.md). Do not enable this provider until a genuine trained checkpoint and compatible runtime are available.

Check `/api/health` or `/api/models/readiness` for current model states. `MODEL_UNAVAILABLE` means analysis can be degraded; it does not imply an empty, healthy inspection. Review [model evaluation limitations](docs/model_accuracy_audit.md) before interpreting model metrics.

## Tests and checks

From the repository root:

```powershell
$env:PYTHONPATH = 'backend'
backend/.venv/Scripts/python.exe -m pytest backend/tests -q
npm run lint
npm run build
```

Browser-driven workflow tests require Docker/MongoDB and Chromium:

```powershell
npx playwright install chromium
npm run test:e2e
```

The browser suite uses its own database and temporary upload directory. Current validation evidence and limitations are recorded in the [Phase 13 test report](docs/phase13_test_report.md) and [browser regression report](docs/phase13_browser_regression.md).

## Dataset and training safety

Training datasets, generated crops, checkpoints and evaluation outputs belong outside Git. Do not use held-out test stations for training, tuning or threshold selection. Dataset certification and GPU execution are tracked separately from application readiness; see the [Phase 12 dataset report](docs/phase12_dataset_certification.md), [Phase 13 acceptance report](docs/phase13_acceptance_report.md), and `backend/training/README.md`.

The current Windows host has no CUDA-capable NVIDIA GPU or installed MMDetection runtime. Training and real Mask R-CNN inference must run in the documented Linux/CUDA environment after the training data is certified. Fixture-based tests verify software contracts only.

## Authentication and deployment

For deployment, configure OIDC/JWKS bearer-token validation using `AUTH_ENABLED=true`, `AUTH_ISSUER`, `AUTH_AUDIENCE`, and an HTTPS `AUTH_JWKS_URL`. `AUTH_ENABLED=false` is a local development bypass and must not be used in production. Apply request rate limits at the API gateway and retain the configured upload size/count limits. Review [architecture and deployment notes](docs/architecture.md) before exposing the service.

## Licensing

This repository has no project-level `LICENSE` file, so do not assume that the application source is cleared for redistribution or proprietary deployment. Third-party packages and datasets retain their own terms. In particular, review the [Phase 13 security and licensing report](docs/phase13_security_licensing_review.md) before deployment or redistribution.
