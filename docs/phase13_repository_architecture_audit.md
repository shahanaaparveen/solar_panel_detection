# Phase 13 repository architecture audit

## Scope and preservation

Branch observed: `feature/solar-inspect-release-integration`. The starting tree already contained extensive modified and untracked application, dataset and report artifacts. No reset, clean, checkout, revert, commit, push or merge was run. The original worker container was inspected read-only and left running.

Phase 12 findings reviewed: the certification and training reports say crop certification is incomplete, station 012 is active, the other training stations are queued, only 009/010 were previously certified, no trained detector exists, and the host lacks CUDA/MMDetection. Phase 12 inference integration correctly identified the Ultralytics-only loader as the blocker; Phase 13 adds a provider route without moving MMDetection into FastAPI dependencies.

## Runtime path

`backend/main.py` upload route → Mongo project/image records and filesystem uploads → analysis job and `vision.inference.job_processor.process_analysis` → `analyze_image` for defect roles and `detect_panels` for RGB panel segmentation → `vision.models.model_registry.ModelRegistry` → Ultralytics or selected MMDetection adapter → EXIF-oriented RGB preprocessing / tiled inference → `Detection` plus versioned `geometry_v2` → existing panel postprocessing and row mapping → job-scoped panel, detection, finding and model-run collections → mapping/report endpoints → React workflow and polygon overlay.

| Boundary | Implementation | Phase 13 change |
|---|---|---|
| Role/config selection | `backend/vision/config.py` | Framework/config settings added; three roles remain independent |
| Registry/loading | `backend/vision/models/model_registry.py` | Framework dispatch, truthful states, capabilities and unload |
| Framework adapter | `backend/vision/models/mmdetection_adapter.py` | New lazy, panel-only MMDetection Mask R-CNN adapter |
| Mask geometry | `backend/vision/inference/segmentation_geometry.py` | Reused; actual masks become original-frame multi-polygons |
| Mapping | `backend/vision/inference/panel_detector.py`, existing mapping service | Existing numbering retained; prediction provenance attached |
| Persistence | `backend/vision/inference/job_processor.py`, `backend/database.py` | Model framework is recorded; per-job panel keys retained |
| UI | `WorkflowAnalysis.jsx`, `WorkflowMapping.jsx` | Existing unavailable-state message retained; environment unavailable recognized |

Ultralytics coupling remains isolated to the existing branch in `base_detector.py`. MMDetection imports occur only within adapter load. Its framework is rejected for RGB/thermal defect roles.

## Limits

No checkpoint, MMDetection runtime, GPU or independent model output was available. Phase 13 validates the seam using deterministic fixtures and browser-level unavailable behavior; it does not validate genuine model inference. No report establishes accuracy or model readiness.
