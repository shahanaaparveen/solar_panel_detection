# Phase 8 Solar Inspect integration

**Status: BLOCKED for actual model results.** The existing Phase 6 multi-polygon geometry and application contracts are implemented and tested with synthetic geometry and degraded/model-unavailable jobs. No real segmentation checkpoint or prediction is available to verify registry loading, checksum validation, mask persistence, panel mapping, row/column numbering, or frontend overlays with genuine model output.

Integration sequence once a model passes validation:

1. Register the panel model as experimental with an explicit manifest/checksum; keep RGB and thermal defect roles unavailable.
2. Load only after manifest schema, role, architecture and SHA-256 validation.
3. Preserve original image dimensions and convert tile masks back to full-image pixel coordinates.
4. Convert each instance mask to all polygon components under the Phase 6 geometry contract, retaining detection identity and class/score provenance.
5. Persist result records under the correct inspection/job and test isolation/reload using MongoDB.
6. Exercise mapping, registration, association, incomplete inspection/report paths and frontend overlays using actual validation predictions.

Do not enable this role for production or imply that the other two model roles are ready. No fabricated detections or masks may be used as model evidence.
