# Solar Inspect architecture and request flow

Audit date: 2026-11-30. See [project guide](project_guide.md) for the repository tour and [prototype acceptance report](prototype_acceptance_report.md) for verification evidence.

## Components

```mermaid
flowchart LR
  Browser[React + Vite workflow] -->|REST; bearer token when configured| API[FastAPI application]
  API --> Auth[OIDC / JWKS authorization]
  API --> DB[(MongoDB; explicit mongomock fallback only when opted in)]
  API --> Files[Validated image files]
  API --> Jobs[Analysis job processor]
  Jobs --> Pre[Image decode and EXIF orientation]
  Pre --> Registry[Role-specific model registry]
  Registry --> Panel[Panel detector]
  Registry --> RGBDefects[RGB defect inference]
  Registry --> ThermalDefects[Thermal defect inference]
  Panel --> Mapping[Postprocess, regions, rows, columns, image-local IDs]
  ThermalDefects --> Registration[Evidence-checked RGB/thermal registration]
  RGBDefects --> Association[Spatial defect-to-panel association]
  Registration --> Association
  Association --> Dedup[Cross-image deduplication]
  Dedup --> Aggregate[Panel and quality summaries]
  Aggregate --> DB
  DB --> Reports[Traceable report snapshot]
  Reports --> API
  API --> Browser
```

## Data flow

1. The frontend uploads RGB or thermal files to a project-scoped API route. The backend applies file-count, byte-size, decoded-format, and image-dimension checks, stores accepted files under generated names, and records image metadata and SHA-256. The UI reports selected files separately from Axios request-transfer progress.
2. An idempotency key creates or returns an analysis job. The worker processes each image independently, loads the actual role-specific checkpoint, and records model-run provenance. Missing or invalid checkpoints result in explicit unavailable/error states; they do not create predicted detections.
3. RGB panel detections are validated, clipped to image bounds, deduplicated, grouped into spatial regions, clustered into rows and columns, and assigned image-local IDs. Missing grid slots are diagnostics and are never persisted as panels. Local numbering is deterministic within the image mapping; it is not a global site identity.
4. Registration attempts are accepted only after geometric and match-quality validation. Unverified image pairs retain image-local panel identities. A single homography is an assumption to inspect, not a guarantee for cameras with different optics or capture times.
5. Association uses defect/panel geometry. RGB findings use mapped geometry in their source image. Thermal findings require an accepted registered transform into the reference RGB image. Ambiguous or weak matches remain reviewable/unassigned.
6. Cross-image deduplication uses verified transforms and keeps source evidence. Aggregation is derived from mapped panels and persisted findings; it does not claim site-wide unique physical totals when identity is unverified.
7. Reports snapshot job findings, model runs, image results, and images. Incomplete jobs produce `DRAFT_INCOMPLETE` reports.

## Main API routes

| Purpose | Routes |
| --- | --- |
| Health and model readiness | `GET /api/health`, `GET /api/models/readiness` |
| Project and upload | `/api/projects`, `/api/projects/{id}/upload`, `/api/projects/{id}/images/{image_id}/content` |
| Analysis jobs | `POST /api/projects/{id}/analyze`, `/analysis/{job_id}`, `/analysis/{job_id}/retry` |
| Results | `/detections`, `/panels`, `/findings` under a project |
| Registration | `/registration`, `/registration/auto`, `POST /registration` under a project |
| Mapping and association | `/mapping/analyze`, `/mapping`, `/mapping/quality`, `/association/analyze`, `/association/summary` |
| Reports | `POST /api/projects/{id}/report`, `GET /api/projects/{id}/report`, `GET /api/reports` |

Project routes use project-access dependencies, while collection endpoints apply user authorization. `backend/.env.example` sets `AUTH_ENABLED=false` as an explicit local-development convenience; code defaults to auth enabled when unset. Production must configure trusted OIDC/JWKS and MongoDB. MongoDB is required by default; startup fails if it cannot connect. Mongomock is available only when `ALLOW_IN_MEMORY_DEVELOPMENT=true` is explicitly set, and health labels it `IN_MEMORY_DEVELOPMENT` as non-persistent.

## Artifacts and external validation

Model files are expected at `backend/models/panel_detection.pt`, `backend/models/thermal_defects.pt`, and `backend/models/rgb_defects.pt` unless role paths are overridden. Each deployed model needs a sibling JSON manifest with class mapping and checkpoint SHA-256. The optional DJI Thermal SDK is resolved only from `DJI_TSDK_DIR`. No checkpoints, calibrated thermal data, held-out labels, or site/flight evaluation split are included in this checkout; model accuracy and field performance are therefore unmeasured. The latest browser verification ran the API with MongoDB `CONNECTED`, local development auth disabled, and model analysis `DEGRADED` because all three checkpoints are absent.

Configuration is documented in `backend/.env.example`; model manifests and validation are documented in `backend/vision/README.md`; evaluator inputs and metrics are in `backend/evaluation/README.md`.
