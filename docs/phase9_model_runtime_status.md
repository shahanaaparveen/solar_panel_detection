# Phase 9 Model Runtime Status

Health endpoint observation: HTTP `200`, application `ALIVE`, analysis service `DEGRADED`.

| Role | Runtime status | Configured | Version / SHA | Browser/API evidence |
|---|---|---:|---|---|
| `panel_detection` | `MODEL_UNAVAILABLE` | No | `unversioned` / null | Mapping view states panel weights are unavailable; panel result contains no geometries and reports `MODEL_UNAVAILABLE`. |
| `rgb_defect_detection` | `MODEL_UNAVAILABLE` | No | `unversioned` / null | Real RGB image result has zero detections and explicit unavailable status/message. |
| `thermal_defect_detection` | `MODEL_UNAVAILABLE` | No | `unversioned` / null | Health status confirms unavailable; no genuine thermal file was uploaded, so no thermal inference was attempted. |

Both complete browser jobs were `PARTIALLY_COMPLETED`, with one image processed and one partial result. Reports remain `DRAFT_INCOMPLETE`; the UI says that zero detections are not a healthy finding. The API record snapshots show `checkpointSha256: null`, no model version, and model runs with `MODEL_UNAVAILABLE` for the exercised RGB and panel roles.

No model accuracy, readiness, healthy-panel count, or genuine inference success is claimed. Independent labelled evaluation data and verified checkpoints for all roles remain prerequisites. Runtime evidence: `D:\SolarInspectTraining\reports\phase9\retry_1\end_to_end_report.json` and `retry_2\end_to_end_report.json`.
