# Solar Inspect project guide

Audit date: 2026-11-30. This guide describes the checked-in implementation and the current local checkout, including its missing model assets.

## What the project does

Solar Inspect is a web application for organizing drone RGB and thermal images into solar inspection projects. The backend validates and stores uploaded images, creates analysis jobs (the current inspection-run record), runs role-specific computer-vision models when their verified weights are installed, maps panel detections into image-local rows and columns, and connects findings to panels when the geometry provides enough evidence. It can persist inspection records and generate report snapshots.

The intended users are an inspection operator and a reviewer. The operator creates a project, uploads image sets, starts analysis, and reviews mapping and findings. The reviewer checks uncertain associations and the report. A missing model is an explicit unavailable state: the software may exercise job, mapping, and report paths, but it must not represent a missing-model run as a clean inspection.

## Architecture and data flow

```mermaid
flowchart LR
  Drone[Drone RGB + thermal files] --> Web[React workflow]
  Web -->|multipart upload| API[FastAPI]
  API --> Validate[Format, size, dimensions, SHA-256]
  Validate --> Store[Image files + image records]
  Web -->|start job| Job[Background analysis job]
  Store --> Job
  Job --> Prep[Decode + EXIF orientation]
  Prep --> Registry[Role-specific model registry]
  Registry -->|RGB| Panel[Panel detector]
  Registry -->|RGB| RGBDefect[RGB defect detector]
  Registry -->|thermal| ThermalDefect[Thermal defect detector]
  Panel --> Mapping[Panel postprocessing + row/column map]
  RGBDefect --> Associate[Geometry-based association]
  ThermalDefect --> Register[RGB/thermal registration]
  Register --> Associate
  Associate --> Dedup[Cross-image finding consolidation]
  Mapping --> Aggregate[Panel aggregation]
  Dedup --> Aggregate
  Aggregate --> DB[(MongoDB or reported dev fallback)]
  DB --> Report[Report snapshot]
  Report --> Web
```

### Processing stages

1. **Project and upload.** The React workflow calls the project and upload endpoints. FastAPI accepts RGB or thermal files, checks the decoded image format, file size, image dimensions, and project association, generates a storage name, computes SHA-256, and records dimensions and metadata. Duplicate content of the same image type within a project is rejected.
2. **Preprocessing.** `backend/vision/preprocessing/image_loader.py` opens and validates images, applies EXIF orientation, and gives model code a consistent decoded representation. Thermal inference uses the grayscale modality path configured by its role contract. Ordinary grayscale imagery is not radiometric temperature data.
3. **Model inference.** `backend/vision/models/model_registry.py` resolves each role's path and settings, validates the manifest/checksum, and loads the model lazily. `panel_detection`, `rgb_defect_detection`, and `thermal_defect_detection` are separate roles. Without usable weights the run records unavailable/error status; no detections are substituted.
4. **Panel mapping.** RGB panel detections are checked and postprocessed, grouped by orientation/region, clustered into rows and columns, and numbered in an image-local frame. Missing grid positions are gaps, not invented panels. An image-local ID does not prove a stable site-wide physical panel identity.
5. **Registration and association.** Registration computes and validates geometric transforms. RGB detections can be associated directly with mapped RGB panels using spatial overlap. Thermal detections require an accepted transform into RGB coordinates. Weak or ambiguous evidence stays unregistered, unassigned, or review-required.
6. **Deduplication and aggregation.** Finding consolidation combines observations only when supported by identity, geometry, category, and registration evidence; source observations remain in evidence references. Panel aggregation derives status from the mapped panel, findings, and analysis completion. A panel with an incomplete run is not declared healthy.
7. **Report.** The report endpoint snapshots project and job state, image/model-run provenance, findings, mapping/registration summaries, and limitations. Incomplete analysis is represented as incomplete/draft state.

## Technologies actually used

| Technology | Use in this repository |
| --- | --- |
| Python | Backend, computer-vision, model registry, evaluation, and tests |
| FastAPI / Pydantic | REST API, request validation, background jobs, and response models |
| React / JavaScript / Vite | Single-page browser app, workflow pages, development server, and production build |
| OpenCV / NumPy | Image processing, geometry, registration, and vision algorithms |
| Pillow | Image decoding, format checks, dimensions, and EXIF handling |
| PyTorch / Ultralytics YOLO | Model runtime dependencies and YOLO inference integration; actual inference requires supplied compatible checkpoints |
| PyMongo / MongoDB | Persistent collections and indexes; mongomock is an explicitly reported development fallback when MongoDB cannot connect |
| JWT / OIDC JWKS | Optional API bearer-token validation and project authorization when `AUTH_ENABLED=true` |
| Pytest / HTTPX | Backend unit and API integration tests |
| Recharts | Frontend chart components/dependency for dashboard visualizations |

## Repository map

### Backend and AI

| Path | Purpose and data flow |
| --- | --- |
| `backend/main.py` | FastAPI application, project/image/job/result/report API, upload validation/storage, health and model readiness. It delegates heavy analysis to the job processor and includes the registration, mapping, and association routers. |
| `backend/auth.py` | Development-auth status, JWT/JWKS validation, user claims, admin and project access filters. |
| `backend/database.py` | Mongo client, collections, indexes, and explicitly opt-in mongomock fallback. Normal startup fails fast without MongoDB. Results, mappings, and registrations retain job-scoped records. |
| `backend/routers/registration.py` | Pairwise and automatic RGB/thermal image registration endpoints and registration overview. |
| `backend/routers/mapping.py` | Project panel-map analysis, snapshots, mapping-quality results, and registration-assisted site identity. |
| `backend/routers/association.py` | Finding-to-panel association refresh and project association summary. |
| `backend/routers/schemas.py` | Shared route schemas and serialization helpers for those routers. |
| `backend/vision/config.py` | Thermal hybrid/radiometric configuration. |
| `backend/vision/models/model_registry.py` | Model role configuration, manifest/checkpoint checks, model caching, readiness, and load errors. |
| `backend/vision/models/model_manifest.py` | Manifest schema/validation and checksum-related metadata. |
| `backend/vision/preprocessing/image_loader.py` | Safe image loading and modality-aware preprocessing metadata. |
| `backend/vision/inference/inference_pipeline.py` | Defect model dispatch by RGB/thermal modality. |
| `backend/vision/inference/panel_detector.py` | RGB panel model adapter and panel output normalization. |
| `backend/vision/inference/hybrid_thermal_detector.py` | Optional thermal pixel/SDK analysis and configured YOLO path with explicit routing/fallback status. SDK availability does not imply calibrated radiometric input. |
| `backend/vision/inference/job_processor.py` | Per-image job processing, model-run records, detections, panel results, finding association, progress/status updates, and failure isolation. |
| `backend/vision/mapping/` | Geometry, orientation estimation, region handling, row/column clustering, stable image-local numbering, and panel postprocessing. |
| `backend/vision/registration/` | Feature extraction/matching, homography estimation, registration diagnostics, and acceptance checks. |
| `backend/vision/association/` | Polygon/spatial matching, association validation, cross-image consolidation, and panel-level aggregation. |
| `backend/evaluation/` | Dataset loading, ground truth, detection/segmentation metrics, per-class metrics, latency/error visualization, evaluation reports, and validation-only confidence calibration. |
| `backend/scripts/validate_models.py` | Validate configured model artifacts/manifests. |
| `backend/scripts/evaluate_models.py` | Run evaluator against an annotated dataset and configured model roles. |
| `backend/training/train_panel_detection.py`, `train_rgb_defects.py`, `train_thermal_defects.py` | Role-specific YOLO transfer-learning entry points. They require a real dataset YAML plus group-disjoint split provenance and never train on the held-out test split. |
| `backend/tests/` | API contract, auth, registry, evaluation, mapping, inference contract, thermal routing, and vision algorithm tests. |
| `backend/models/thermal_defects.json` | Thermal manifest metadata. Its checkpoint is absent and its reported metadata/metrics are not independently verified. |

### Frontend

| Path | Purpose and data flow |
| --- | --- |
| `src/main.jsx` / `src/App.jsx` | React entry point and top-level navigation/project workflow state. |
| `src/api.js` | Axios client, in-memory bearer token injection, and typed-by-convention API wrappers. Upload progress is forwarded from Axios to the upload page. |
| `src/pages/Login.jsx` | Application entry/login screen. It is a client-side prototype gate; API security is enforced independently by FastAPI configuration. |
| `src/pages/ProjectsPage.jsx`, `NewProjectInfo.jsx`, `ProjectDetail.jsx` | Project list, project form, project details, and workflow entry. |
| `src/pages/WorkflowLayout.jsx` | Step navigation and state handoff among inspection pages. |
| `src/pages/workflow/WorkflowUpload.jsx` | RGB/thermal file selection, batch uploads, API transfer progress, analysis-job start and polling. |
| `src/pages/workflow/WorkflowAnalysis.jsx` | Displays processed images and inference results. |
| `src/pages/workflow/WorkflowMapping.jsx` | Mapping/registration/association views and panel-level summaries. |
| `src/pages/workflow/WorkflowSummary.jsx` | Inspection summary metrics and review state. |
| `src/pages/workflow/WorkflowReports.jsx`, `WorkflowReportPreview.jsx` | Report save, list, preview, and download flow. |
| `src/pages/` (other dashboard/report pages) | Additional project, dashboard, image analysis, panel mapping, and report views. |
| `src/mockData.js` | UI sample data source; it is not evidence of model inference or evaluation. |

## Key API and record flow

| Operation | Endpoint |
| --- | --- |
| Health/readiness | `GET /api/health`, `GET /api/models/readiness` |
| Projects | `GET/POST /api/projects`, `GET/PUT/DELETE /api/projects/{project_id}` |
| Upload/content | `POST /api/projects/{project_id}/upload`, `GET /api/projects/{project_id}/images/{image_id}/content` |
| Analysis job | `POST /api/projects/{project_id}/analyze`, `GET /api/projects/{project_id}/analysis/{job_id}`, `POST .../retry` |
| Results | `GET .../detections`, `GET .../panels`, `GET .../findings`; `POST .../images/{image_id}/panels` |
| Registration | `POST .../registration`, `POST .../registration/auto`, `GET .../registrations`, `GET .../registration` |
| Mapping | `POST .../mapping/analyze`, `GET .../mapping`, `GET .../mapping/quality` |
| Association | `POST .../association/analyze`, `GET .../association/summary` |
| Reports | `POST .../report`, `GET .../report`, `GET /api/reports` |

Image records link to a project and include an `imageId`, modality, storage path, dimensions, metadata, checksum, and upload time. Analysis jobs contain image-level processing states and a job ID. Detections, model runs, panel maps, findings, registration results, associations, and reports carry project/job/image references where relevant.

## Current limits

This checkout has no `.pt` checkpoints, no dataset YAML, no YOLO annotation tree, and no labeled independent test set. The only model manifest is `backend/models/thermal_defects.json`; it describes an absent checkpoint and includes unverified claimed metrics. The working-tree upload store has 99 small 64×48 PNG files with five distinct hashes; it is not a labeled or independent accuracy dataset. Therefore actual panel/defect inference and accuracy are unavailable here. Registration, association, mapping, and aggregation software can still be exercised with controlled fixtures, but those fixtures do not establish model performance.

The local setup provides MongoDB through Docker Compose with a named persistent volume. The API must report `CONNECTED` and `persistent: true` for durable workflows. An explicitly enabled in-memory fallback is non-persistent and intended only for isolated tests. Local auth may be disabled only for development; production must use trusted OIDC/JWKS settings and deployment controls.

See [architecture](architecture.md), [model accuracy audit](model_accuracy_audit.md), [model asset onboarding](model_asset_onboarding.md), [evaluation report](model_evaluation_report.md), [local setup](local_setup.md), and [prototype acceptance](prototype_acceptance_report.md).
