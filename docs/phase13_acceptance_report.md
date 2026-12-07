# Phase 13 acceptance report

Snapshot date: 2026-12-04 (Asia/Kolkata). This report distinguishes software contract tests from execution of a real trained model.

| ID | Criterion | Status | Evidence / limit |
|---|---|---|---|
| A | Repository/runtime audited without destructive changes | PASS | Branch/status captured; no destructive Git operation |
| B | Original crop worker preserved | PASS | Same container ID, running; station 012 active |
| C | Existing Ultralytics provider still works | PASS | Existing fake-provider/inference regressions pass in full suite |
| D | Versioned model-agnostic contract implemented | PASS | `InstancePrediction` and legacy-compatible aliases |
| E | MMDetection adapter implemented | PARTIAL | Lazy adapter and registry path implemented; actual runtime absent |
| F | Missing MMDetection/checkpoint handled safely | PASS | Explicit readiness/reason tests; no fallback predictions |
| G | Actual-mask-to-polygon conversion implemented | PASS | Fixture mask unit test preserves components and holes |
| H | Multi-polygon geometry contract preserved | PASS | Phase 6 geometry tests pass |
| I | Panel mapping consumes normalized predictions | PARTIAL | Shared mapping adapter and panel path tested with fixtures; no genuine MMDet output |
| J | MongoDB persistence contract implemented | PASS | Browser test persisted model runs, panels, mappings, registrations and reports in isolated Mongo DB |
| K | Job/project isolation verified | PASS | Two-job E2E and reload assertions passed |
| L | Frontend displays truthful model states | PASS | Browser verified explicit unavailable status and zero findings |
| M | Test fixtures isolated from production inference | PASS | Fixture-only paths in tests; MMDet adapter requires final-fit manifest/hash |
| N | Backend/frontend regression tests pass | PASS | 127 backend passed, 1 skipped; lint/build pass; one E2E pass |
| O | Playwright regression completed | PASS | Browser upload/degraded workflow E2E pass; screenshot/trace/network record captured |
| P | GPU environment specification prepared | PASS | Existing pinned Linux/CUDA scaffold documented |
| Q | GPU compatibility validated on actual hardware | BLOCKED | No NVIDIA GPU, driver/tool, CUDA Torch or MMDetection runtime |
| R | Reproducible training handoff prepared | PASS | Existing official config/training wrapper documented; not executed |
| S | Dataset certification completed | BLOCKED | Station 012 active; nine training stations queued; no release certification |
| T | Genuine Mask R-CNN training completed | BLOCKED | No compatible GPU/runtime and no certified dataset |
| U | Genuine model inference validated | BLOCKED | No trained checkpoint or MMDetection runtime |
| V | Independent accuracy evaluation completed | BLOCKED | No frozen trained checkpoint or independent labelled evaluation |

## Exact validation

- Backend: `PYTHONPATH=backend backend/.venv/Scripts/python.exe -m pytest backend/tests -q` — **127 passed, 1 skipped**, exit 0.
- Frontend lint: `npm run lint` — exit 0.
- Frontend production build: `npm run build` — exit 0.
- Browser E2E: `SOLAR_E2E_API_PORT=8001 SOLAR_E2E_UI_PORT=5174 npm run test:e2e` — **1 passed**, exit 0; MongoDB real local container, isolated database and upload path.

## Current blockers

The crop worker is not complete, the dataset is not released, this host is CPU-only, all three model checkpoints are absent, MMDetection is not installed, and no independent evaluation set has been run. Therefore S/T/U/V stay BLOCKED. No trained model, genuine inference, accuracy or AI readiness is claimed. The next phase should wait for the current crop generation to finish, certify the training split, validate a Linux/CUDA host and train/validate a checkpoint before enabling it in app configuration.
