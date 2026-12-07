# Solar Inspect Phase 9 Acceptance Report

**Run date:** 2026-12-03 (Asia/Kolkata)  
**Branch:** `feature/solar-inspect-release-integration`  
**Frontend:** `http://127.0.0.1:5173/`  
**Backend:** `http://127.0.0.1:8000/`  
**Evidence root:** `D:\SolarInspectTraining\reports\phase9\`

The run used two independent Chromium workflows, each with a real PVIS-10K training-side RGB image (`train/009`, not a held-out test station). Both uploads completed over the browser-to-API network and both analysis jobs ended in the explicitly degraded `PARTIALLY_COMPLETED` state. Model predictions were not fabricated.

## Acceptance matrix

| ID | Criterion | Result | Evidence / limitation |
|---|---|---|---|
| A | Backend starts without unexpected errors | PASS | Health returned HTTP 200 and `ALIVE`; see per-run `backend_logs/` and `runtime` in each `end_to_end_report.json`. |
| B | MongoDB remains healthy | BLOCKED | Docker daemon unavailable; MongoDB is not running. Runtime explicitly reports `IN_MEMORY_DEVELOPMENT`, `persistent=false`. |
| C | Frontend loads in Chromium | PASS | Two full Chromium workflows; HTTP 200; title `Solar Inspect – AI Powered Inspection`. |
| D | No unexpected JavaScript exceptions | PASS | 0 console errors and 0 `pageerror` events in both full runs. |
| E | No unexplained failed network requests | PASS | 0 failed requests and 0 HTTP errors in both runs. |
| F | Project creation through browser | PASS | Two isolated test projects created through the actual form. |
| G | Inspection/job creation through browser | PASS | Each UI workflow created an analysis job (`202` accepted). |
| H | RGB upload | PASS | Real 5280×3956 RGB JPEG transferred; upload API returned `200`; backend stored image metadata and SHA-256. |
| I | Thermal upload where valid data is available | PARTIAL | No suitable genuine thermal example was available for this run. UI displayed “No thermal images uploaded”; no thermal image or prediction was invented. |
| J | Upload progress reflects actual transfer | PARTIAL | Network transfer and stored-file metadata were verified. The roughly 3.1 MB upload completed too quickly to capture an intermediate progress percentage. |
| K | Job status transitions are accurate | PASS | Jobs reached `PARTIALLY_COMPLETED`, 100%, with one partial image; UI stated model/image results were unavailable. |
| L | Model statuses are truthful | PASS | Health reports all three roles as `MODEL_UNAVAILABLE`; analysis and mapping screens explain the missing model results. |
| M | No fake predictions | PASS | Persisted result rows contain zero detections with `MODEL_UNAVAILABLE`; report warns zero detections are not a healthy finding. |
| N | Genuine model inference | BLOCKED | No verified checkpoints/manifests are configured for any role. No accuracy or readiness claim is made. |
| O | Mapping status displayed correctly | PASS | Mapping screen reports unavailable panel weights and no detections; API mapping is `NO_PANEL_DETECTIONS`. |
| P | Defect association status | BLOCKED | No real findings or panel geometry exist to associate while models are unavailable. No association quality is claimed. |
| Q | Report generation | PASS | Saved report API returned `200`; persisted report status is `DRAFT_INCOMPLETE` and carries the degraded job state. |
| R | Reload restores persisted state | PARTIAL | Reload restored project, job, and report during the same backend process. Durability across a backend restart cannot be established with in-memory storage. |
| S | Second job does not overwrite first | PASS | Two job IDs were queried independently; both retained their own `PARTIALLY_COMPLETED` status and panel rows. |
| T | Screenshots captured and visually inspected | PASS | Workflow screenshots inspected at analysis, mapping, and report stages; responsive dashboard captures at 1024×768 and 768×1024 were also inspected. |
| U | Playwright trace/video evidence | PASS | Full workflow trace ZIP and WebM video saved for each run. |
| V | Critical/high runtime errors resolved or externally blocked | PARTIAL | No browser/runtime API errors in the two cycles. MongoDB/Docker and missing model assets remain external blockers. Initial automation selector mismatch was fixed in the retry script. |
| W | Full regression tests | PASS | Backend: 113 passed, 1 skipped. Frontend lint/build and npm audit passed. The repo has no separate frontend unit-test script; live-browser E2E was run twice. |
| X | Repeated browser workflow | PASS | Two full UI-driven project/upload/analysis/mapping/report/reload cycles completed; each also checked a second job for isolation. |

## Regression commands and results

Commands run on this checkout:

```powershell
backend\.venv\Scripts\python.exe -m pip install pycocotools==2.0.10
backend\.venv\Scripts\python.exe -m pytest
npm run lint
npm run build
npm audit --audit-level=low
git diff --check
```

Results: `113 passed, 1 skipped`; lint passed; production build passed; audit reported `0 vulnerabilities`; `git diff --check` passed (Git emitted only line-ending notices). `pycocotools` was installed into the existing local virtual environment to satisfy an existing crop-audit test import; no dependency manifest was edited for this test run.

The repo's `npm run test:e2e` command was not used because it starts Docker MongoDB and its Playwright config requires persistent MongoDB with `reuseExistingServer=false`. Instead, the live app was exercised twice using Playwright + installed Google Chrome, with no mocks and with the actual local backend. The separate E2E script remains available for a Docker/Mongo-enabled run.

## Remaining acceptance blockers

- Start Docker/MongoDB and repeat the tests against persistent storage, including a backend restart durability check.
- Provide verified panel, RGB-defect, and thermal-defect model assets plus independent labelled evaluation data before measuring model accuracy.
- Provide an appropriate genuine thermal image and a calibrated RGB/thermal pair before validating thermal upload, registration, association, and cross-modality deduplication.
- Recheck the long-running Phase 8 crop container: the Docker daemon could not be reached in this session. Its last stored monitor snapshot is stale and must not be treated as a current status.
