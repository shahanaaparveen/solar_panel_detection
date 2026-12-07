# Phase 8 real segmentation inference

**Status: BLOCKED; no trained Mask R-CNN checkpoint or genuine validation mask predictions exist.** No synthetic geometry output is presented as model inference.

| Evidence | State |
|---|---|
| Checkpoint file and SHA-256 | None |
| Model load / model-registry entry | Not exercised with a genuine checkpoint |
| Validation images predicted | 0 |
| Non-empty in-bounds instance masks | Not measured |
| Mask-to-polygon conversion | Software contract exists; genuine predicted masks not available |
| Full-image tiled prediction/stitching | Not validated with genuine model output |
| Cross-tile panel duplicate suppression | No genuine prediction evidence |
| RGB/thermal defect models | `MODEL_UNAVAILABLE`; no assets or outputs to claim |
| MongoDB prediction/job persistence | Existing application contracts do not substitute for genuine model inference |
| Box/mask metrics, IoU, Dice, latency | None measured |

## Gate before integration

Complete all official training data crops, geometry/lineage audits and manifests; build and pass Linux/CUDA/MMCV operator preflight; train the official ten-epoch Mask R-CNN baseline from the recorded original initialization; verify checkpoint hash; then run genuine predictions only on the development validation station(s). Check mask dimensions, nonempty values, polygon validity and source-image coordinate offsets. Render visual overlays and calculate metrics against held-back development labels before attempting Solar Inspect model-registry, persistence, mapping and frontend integration. Keep the candidate `EXPERIMENTAL`; do not set any production model role to available based on a config, unit test or placeholder.

The nine official test stations remain sealed until the model/config/postprocessing choices and candidate are frozen. No test image or annotation was read for this report.
