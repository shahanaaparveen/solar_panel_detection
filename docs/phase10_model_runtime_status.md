# Phase 10 Model Runtime Status

The live `/api/health` and `/api/models/readiness` endpoints report all three roles as `MODEL_UNAVAILABLE`, `configured=false`, with no checkpoint hash:

| Role | Runtime state | Required external blocker |
|---|---|---|
| `panel_detection` | MODEL_UNAVAILABLE | A deployment-approved panel detector/segmenter checkpoint and matching manifest are not installed |
| `thermal_defect_detection` | MODEL_UNAVAILABLE | Thermal checkpoint and validated thermal input pipeline are absent |
| `rgb_defect_detection` | MODEL_UNAVAILABLE | RGB defect checkpoint and validated class manifest are absent |

Experimental panel detection checkpoints exist under the external training directory, but they have not been promoted into the backend model registry with a verified deployment manifest and independent labelled test evaluation. They do not establish segmentation readiness. A ResNet-50 initialization file is not a trained deployable defect model. A thermal manifest without its checkpoint does not make that role available.

Browser/API results correctly persist `MODEL_UNAVAILABLE`, empty findings/panel arrays, and `PARTIALLY_COMPLETED` jobs. The report is `DRAFT_INCOMPLETE`; the UI warns that zero detections do not imply a healthy inspection. No accuracy or readiness claim is made. See [model asset onboarding](model_asset_onboarding.md) for the repository's required asset package and evaluation gates.
