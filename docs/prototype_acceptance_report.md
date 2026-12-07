# Prototype acceptance report

Updated: 2026-11-30. This report reflects the current working tree after MongoDB persistence, job isolation, UI status, and Chromium E2E work. Browser fixtures are software-only RGB/grayscale images; they do not measure or simulate model accuracy.

## Acceptance matrix

| ID | Requirement | Status | Evidence / remaining condition |
| --- | --- | --- | --- |
| A | Repository and architecture understood | PASS | Existing source and working tree inspected; routes, collections, UI flow, tests, and asset inventory documented in `project_guide.md`. |
| B | Project documentation completed | PASS | Project guide, architecture, accuracy audit, evaluation, local setup, prototype acceptance, and [model asset onboarding](model_asset_onboarding.md) are present. |
| C | RGB and thermal uploads work | PASS | Chromium sent actual multipart requests for a valid 640×480 RGB PNG and a valid 640×480 grayscale thermal PNG; both upload responses were HTTP 200 and Mongo image records retained image ID, modality, dimensions, filename, hash, and project. |
| D | Image preprocessing is consistent | PARTIAL | EXIF-aware decode, modality selection, and role-specific preprocessing contracts are covered by backend tests. Parity against trained models cannot be checked without their training pipeline/checkpoints. |
| E | All model roles load | BLOCKED | Panel, RGB defect, and thermal defect checkpoints are absent. API readiness reports each as `MODEL_UNAVAILABLE`. |
| F | Panel detection with verified weights | BLOCKED | Panel checkpoint and independent labels absent; E2E preserved empty panel results with explicit unavailable status. |
| G | RGB defect detection with verified weights | BLOCKED | RGB checkpoint and independent labels absent; E2E preserved empty detections with explicit unavailable status. |
| H | Thermal detection with verified weights | BLOCKED | Thermal checkpoint absent; ordinary grayscale test imagery is not radiometric temperature data. |
| I | Panel mapping and numbering | PASS | Gap-aware mapping/numbering API and algorithm tests pass; E2E confirmed a missing panel model does not invent mapped panels. |
| J | RGB/thermal registration quality | PARTIAL | A registered synthetic pair passes backend geometry tests. Browser test exercised a real HTTP registration request on test images and persisted an `UNREGISTERED` quality result. No field RGB/thermal pair or labeled correspondence set is available. |
| K | Defect-to-panel association | PASS | Synthetic API integration inserts findings, runs registration-gated association, and verifies the persisted association summary; the synthetic upload-to-report integration also verifies matched/unregistered finding persistence. No real model findings exist to benchmark in this checkout. |
| L | Cross-image deduplication | PASS | Synthetic tests verify evidence-aware duplicate merging and persisted job-scoped mapping snapshots; the browser path confirms empty model output persists as zero findings. No labeled real duplicate groups exist to measure precision/recall. |
| M | Panel-level aggregation | PASS | Tests and E2E confirm incomplete/model-unavailable evidence cannot result in a fabricated healthy panel; zero detected panels gives `healthy_panels: null`. |
| N | MongoDB persistence | PASS | Docker Compose MongoDB reports healthy; E2E health returned `CONNECTED` and `persistent: true`, then API reads returned project/images/jobs/maps/registrations/reports from Mongo after browser reload. A probe record survived Mongo container restart on the named volume. |
| O | Frontend workflow integrated | PASS | Chromium exercised login, project creation, upload progress/network transfers, degraded analysis state, mapping, registration, report save, reload, and saved report view. API result-loading failures now show visible errors instead of silently turning into empty findings. |
| P | Report from persisted results | PASS | E2E saved and reloaded `DRAFT_INCOMPLETE` report with the correct job ID, two image results, three unavailable model-run records, zero findings, and persisted mapping snapshot. A second job/report stayed separately queryable. |
| Q | Automated tests pass | PASS | Backend: **67 passed, 1 skipped**. Chromium Playwright: **1 passed**. Frontend lint/build pass. The one backend skip requires absent thermal weights. |
| R | Security and configuration | PARTIAL | Normal API startup now fails fast when MongoDB is unreachable unless `ALLOW_IN_MEMORY_DEVELOPMENT=true` is explicit. Upload/path validation, OIDC/JWKS, and project authorization tests exist. E2E intentionally used local-only disabled auth; production IdP, secrets, and ingress policy were not verified. |
| S | App starts using documented commands | PASS | `docker compose up -d mongodb` starts persistent local storage; Playwright launched API with auth explicitly disabled for local E2E and Vite, then observed API health and browser routes. |
| T | End-to-end demonstration | PARTIAL | Full software path completed through an honest degraded inspection and persisted draft report. Actual AI detection cannot run without checkpoints. |
| U | Independent model metrics | BLOCKED | No checkpoints, labeled dataset version, or held-out test split. |
| V | At least 80% target supported | BLOCKED | No model performance metric has been measured; no 80% claim is made. |

## Verification commands and outcomes

From the repository root, MongoDB setup:

```powershell
docker compose up -d mongodb
docker compose ps
```

From `backend/`:

```powershell
py -3.14 -m compileall main.py routers vision evaluation scripts training
py -3.14 -m pytest -q -rs
```

Outcome: compile succeeded; **67 passed, 1 skipped**. The skip is `tests/test_hybrid_thermal_detector.py`'s checkpoint-dependent thermal test.

From the repository root:

```powershell
npm run lint
npm run build
npm audit --audit-level=moderate
npx playwright install chromium
npm run test:e2e
```

Outcome: lint/build passed, npm audit found **0 vulnerabilities**, and the Chromium workflow test passed. It verified two actual upload network responses, Mongo `CONNECTED`, all three model roles unavailable, zero fake findings, registration quality status, mapping/deduplication/aggregation persistence, report persistence, and separation of two analysis-job IDs.

Fail-fast database behavior was checked by pointing `MONGO_URI` at an unused local port with `ALLOW_IN_MEMORY_DEVELOPMENT=false`; importing the API raised the expected MongoDB-required startup error. A record in an isolated probe database survived `docker restart solar-inspect-mongodb`; the probe database was then dropped.

## Persistence and job model

The application currently uses an **analysis job as the inspection-run record** rather than a separate `inspections` collection. Images belong to a project; a job snapshots the image IDs it processes. Detections, model runs, findings, panel outputs, mapping snapshots, registrations, and reports are scoped to that job where applicable. MongoDB indexes now allow the same image to retain results across jobs without overwriting a prior inspection. Existing legacy project/image-only indexes are migrated at startup without deleting records.

The local Mongo service uses the named `solar_inspect_mongo_data` Docker volume. `docker compose down` preserves it; `docker compose down -v` removes it.

## Remaining external blockers

1. Supply independently verifiable panel, RGB defect, and thermal defect `.pt` checkpoints and sibling JSON manifests with exact class mapping, preprocessing/task metadata, and checksums.
2. Supply versioned labeled datasets and site/flight/inspection group provenance, plus an untouched final test split for every model role.
3. Validate a real paired RGB/thermal capture set and labeled correspondences; browser software fixtures only show that failed alignment is explicitly recorded.
4. Configure a production OIDC/JWKS issuer and deployment ingress controls before exposing the API beyond local development.

See [model asset onboarding](model_asset_onboarding.md) for exact artifact layout, manifests, dataset format, and verification commands. No AI metric or model readiness is claimed here.
