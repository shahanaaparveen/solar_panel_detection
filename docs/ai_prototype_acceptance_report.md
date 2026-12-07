# Solar Inspect Phase 2 AI acceptance report

**Inspected:** 2026-11-30  
**Branch / starting commit:** `feature/solar-inspect-release-integration` / `1340c91`  
**Working-tree handling:** preserved all existing modifications; no reset, clean, commit, push or merge performed.

This is the Phase 2 snapshot from before public dataset acquisition. It is preserved as historical evidence. Its dataset/model statuses are superseded by the current [Phase 3 acceptance matrix](phase3_acceptance_matrix.md) and [dataset acquisition report](phase3_dataset_acquisition.md).

## Acceptance matrix

The acceptance rule is strict: model criteria cannot PASS without genuine role-appropriate weights and suitable labeled evaluation evidence. Software integration tests do not count as AI performance evidence.

| ID | Requirement | Status | Evidence / remaining blocker |
| --- | --- | --- | --- |
| A | All model assets discovered and inventoried | PARTIAL | Search and classification documented in [ai_asset_inventory.md](ai_asset_inventory.md). Solar files absent; protected Windows directories were not searchable; other project artifacts are incompatible. |
| B | Panel model verified | BLOCKED | No panel checkpoint, manifest or labeled test data. |
| C | RGB defect model verified | BLOCKED | No RGB defect checkpoint, manifest or labeled test data. |
| D | Thermal model verified | BLOCKED | Checkpoint absent; adjacent manifest contains unverified claims. |
| E | All manifests/checksums validated | BLOCKED | No compatible checkpoint/manifest pair. |
| F | Dataset quality audited | BLOCKED | No solar dataset or labels; see [dataset_quality_report.md](dataset_quality_report.md). |
| G | Train/validation/test leakage checked | BLOCKED | No solar capture-group split manifest. |
| H | Panel model independently evaluated | BLOCKED | No model or independent test set. |
| I | RGB model independently evaluated | BLOCKED | No model or independent test set. |
| J | Thermal model independently evaluated | BLOCKED | No model or independent test set; JSON metric claims unreproduced. |
| K | Confidence thresholds calibrated | BLOCKED | No labeled validation predictions. |
| L | Actual model inference integrated | PARTIAL | Role-specific registry and inference path exist, but no model can execute. Missing-model path correctly returns unavailable/degraded status. |
| M | Panel mapping validated with real predictions | BLOCKED | Synthetic software tests only; no genuine detections. |
| N | RGB/thermal registration validated on real pairs | BLOCKED | No real paired captures or ground-truth correspondences. |
| O | Defect-to-panel assignment evaluated | BLOCKED | Synthetic algorithm/API tests only; no labeled real findings. |
| P | Cross-image deduplication evaluated | BLOCKED | Synthetic algorithm tests only; no labeled repeated physical defects. |
| Q | Panel aggregation validated | BLOCKED | Software tests handle missing evidence explicitly; no real model coverage to assess. |
| R | Real findings persist in MongoDB | BLOCKED | Mongo persistence and synthetic software-path records were verified previously; no genuine AI findings exist to persist. |
| S | Frontend visualizes actual AI outputs | PARTIAL | Frontend shows model-unavailable/degraded states and workflow; no verified model output/overlay is available. |
| T | End-to-end real AI inspection succeeds | BLOCKED | Upload-to-incomplete-report path passes; real inference is unavailable. |
| U | Performance metrics independently reproduced | BLOCKED | No matching model artifacts or evaluation dataset. |
| V | Each 80% target achieved | BLOCKED | None of panel AP50, RGB defect AP50, thermal AP50, association F1, or dedup precision/recall has a valid measured result. |
| W | Resource and latency benchmarks completed | BLOCKED | No inference runtime/checkpoint to benchmark; hardware/CUDA not verified. |
| X | Production configuration assessed | PARTIAL | Mongo persistence/local workflow and existing auth configuration are documented; real OIDC, secrets, deployment storage, model volume and production runtime remain unverified. |

## Current answers

- **Working detection models:** none verified or available. The panel, RGB defect and thermal roles all report `MODEL_UNAVAILABLE`.
- **Original baseline metrics / measured improvements:** none independently established. Thermal metric numbers in its JSON manifest are unverified claims, not accepted baseline results. No improvements were measured.
- **80% target:** not demonstrated for any role or downstream association/deduplication metric.
- **Panel mapping:** software algorithms consume detected panel geometry and job-scoped findings; real model-derived mapping is not validated.
- **Frontend workflow:** can upload, run the software workflow, expose model-unavailable/degraded states, and save/reload an incomplete report. It cannot complete a genuine AI inspection until the models and data are supplied.
- **Hardware:** no inference hardware requirement can be benchmarked yet. The Python environment must have a compatible PyTorch/Ultralytics build; CPU/GPU and CUDA must be measured on the deployment host.
- **Deployment blockers:** the three role-specific checkpoints/manifests, labeled group-split datasets, independent test evaluation, real paired RGB/thermal field samples, PyTorch/Ultralytics runtime in the active venv, and production identity-provider/deployment configuration.

## Verification evidence

This Phase 2 pass re-ran:

```powershell
# From backend/
py -3.14 -m compileall -q main.py routers vision evaluation scripts training
py -3.14 -m pytest -q -rs

# From repository root
npm run lint
npm run build
npm audit --audit-level=moderate
npm run test:e2e
py -3.14 backend/scripts/validate_models.py
```

Compilation succeeded; backend tests reported **67 passed, 1 skipped** (thermal checkpoint-dependent test); frontend lint/build passed; npm audit found **0 vulnerabilities**; Chromium E2E reported **1 passed**. MongoDB remained healthy and its ping returned 1. The model validator exited 1 as expected and reported all three configured checkpoint paths missing (`MODEL_UNAVAILABLE`). The tests and E2E establish software behavior only; they do not establish AI accuracy. Re-run training/evaluation after installing the model runtime/assets as listed in [model_training_guide.md](model_training_guide.md) and [model_asset_onboarding.md](model_asset_onboarding.md).

See [model_evaluation_report.md](model_evaluation_report.md), [model_comparison_report.md](model_comparison_report.md), [real_world_validation_report.md](real_world_validation_report.md), and [ai_inference_integration.md](ai_inference_integration.md) for supporting evidence and limitations.
