# AI inference integration status

**Status:** Software integration is implemented for role-specific execution and explicit unavailable states. Genuine inference is blocked because all three compatible checkpoint files are absent.

## Current request path

1. Upload creates image records with modality, dimensions and stored file identity.
2. Analysis creates a job and snapshots the image IDs for job isolation.
3. The processing worker selects the panel, RGB defect or thermal defect role by image modality/task.
4. The registry lazily caches loaded models by role, verifies the adjacent manifest and checkpoint hash, and records model metadata with predictions.
5. Job-scoped detections, model runs, panels/findings, mappings, registration records and reports persist in MongoDB.
6. Model absence/failure is recorded as an explicit status; unavailable models do not create successful empty inference or fabricated findings. Incomplete coverage stays degraded/incomplete.

The browser E2E verified the unavailable-model path and persisted incomplete report. Backend synthetic contract tests exercise normalized detection output and persistence for software-path coverage only; those records are not AI predictions or metrics. See [prototype_acceptance_report.md](prototype_acceptance_report.md).

## Role boundaries and output contract

- `panel_detection` runs only for RGB panel geometry.
- `rgb_defect_detection` runs only for RGB visible-defect findings.
- `thermal_defect_detection` runs only for thermal anomaly findings.
- Registry role, manifest class IDs/names, modality, task, preprocessing and checkpoint checksum must agree before model readiness.
- Persisted inference data should retain job/inspection ID, image ID, model role/version/hash/run ID, class ID/name, confidence, pixel-coordinate bbox/polygon, coordinate convention, timestamp and latency.

Model confidence is not accuracy. The UI should show model/inference state and measured confidence but must not imply a model is accurate because it loaded.

## Current environment and blockers

- Configured checkpoint defaults are `backend/models/panel_detection.pt`, `rgb_defects.pt`, and `thermal_defects.pt`; none exists.
- The thermal JSON next to the absent checkpoint is unverified metadata; see [ai_asset_inventory.md](ai_asset_inventory.md).
- The active backend venv cannot import `torch` or `ultralytics`, although both are declared in `backend/requirements.txt`.
- No Solar Inspect labels or images are available to smoke-test preprocessing or actual outputs.
- CUDA hardware/runtime was not verified.

Do not deploy a checkpoint until the asset is independently sourced and hashed, manifest values are verified from the training record, model names match declared class mapping, real role-specific samples decode correctly, and independent evaluation is reviewed. See [model_asset_onboarding.md](model_asset_onboarding.md).
