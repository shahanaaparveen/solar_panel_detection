# Model and dataset accuracy audit

**Historical Phase 2 audit (2026-11-30).** This records the checkout and roles at that point. Phase 3 subsequently trained and independently evaluated an external RGB panel pilot; its evidence is in [the current model evaluation report](model_evaluation_report.md). This pilot remains outside the application and does not change the three backend roles from `MODEL_UNAVAILABLE`.

## Artifact and dataset inventory

| Role | Checkpoint / checksum | Architecture and classes | Effective candidate settings | Dataset and validation evidence |
| --- | --- | --- | --- | --- |
| Panel detection | Missing: `backend/models/panel_detection.pt`; checksum unavailable | Unknown until weights are supplied | Safe fallback: RGB, size 1024, confidence 0.25, NMS IoU 0.50, detect task | Dataset version, image/annotation counts, class distribution, training dimensions, and metrics unavailable |
| RGB defect detection | Missing: `backend/models/rgb_defects.pt`; checksum unavailable | Unknown until weights are supplied | Safe fallback: RGB, size 1024, confidence 0.25, NMS IoU 0.50, detect task | Dataset version, image/annotation counts, class distribution, training dimensions, and metrics unavailable |
| Thermal defect detection | Missing: `backend/models/thermal_defects.pt`; manifest checksum claim is unverified | Manifest claims YOLO26s, one `hotspot` class (class 0), version `v2` | Manifest claims grayscale, size 640, confidence 0.20, NMS IoU 0.50, detect task; runtime remains unavailable without weights | Manifest names `solar_defects_main_v32_remapped_1class` and 640×640 training dimensions. Dataset counts and annotation counts are absent. |

The local application upload store contains 99 PNGs at 64×48 with only five unique file hashes. These are not a labeled train/validation/test dataset: there are no paired annotation directories or dataset split manifest in the repository. No training notebook or training script was found. No annotation overlays or label corrections were produced because there are no available ground-truth labels to audit.

## Thermal metadata claims

The thermal manifest lists the following values. They are metadata claims, not reproduced metrics; the checkpoint is absent and the evaluation dataset is unavailable.

| Split / source named by manifest | Precision | Recall | AP50 | AP50:95 |
| --- | ---: | ---: | ---: | ---: |
| Public validation, `roboflow_v32_colab` | 0.459 | 0.288 | 0.294 | 0.087 |
| Public test, `roboflow_v32_77imgs_colab` | 0.307 | 0.452 | 0.264 | 0.072 |
| Checkpoint internal train metrics | 0.44778 | 0.27957 | 0.28932 | 0.08727 |

The manifest claims SHA-256 `24115411fcaceec445ed157665bf6d1724d0a1666ef9c61a76647a0a6be5ed55`, but without the checkpoint the checksum cannot be verified. The manifest itself marks model ID, architecture label, version, threshold, NMS value, and deployment timestamp as unverified or guessed. Do not treat them as approved production metadata.

## Configuration correction

Before this change, inference always decoded images as RGB and sent the generic `1024 / 0.25 / 0.50` settings to the model. Normal thermal inference therefore ignored the manifest's grayscale, 640, and 0.20 values. Hybrid YOLO confirmation had a separate grayscale conversion and hard-coded 640/0.20 defaults. Evaluation called the production inference function but selected its default evaluation threshold from the generic config instead of the resolved manifest setting.

The registry now resolves a single role contract in this order: role-specific deployment environment value, adjacent manifest value, documented fallback. It resolves image size, confidence threshold, NMS IoU, color space, task, version, and supported normalization. Thermal grayscale conversion is shared by normal inference, hybrid confirmation, and evaluation. Confidence operating-point calibration is validation-only, requires site-disjoint split provenance, reports thresholds including 0.22, and selects no threshold automatically. NMS IoU, evaluation IoU, and cross-tile duplicate merge IoU remain separate settings.

Fallbacks when no manifest field or override exists: model size 1024, confidence 0.25, NMS IoU 0.50, YOLO detection task, RGB color for RGB roles, grayscale for thermal roles, and Ultralytics uint8-to-0..1 normalization. Role overrides use `PANEL_*`, `RGB_*`, and `THERMAL_*` variables; see `backend/.env.example` and `backend/vision/README.md`.

## Remaining accuracy work

1. Supply and verify each role checkpoint and its class/task/preprocessing manifest.
2. Supply the versioned labeled dataset and group IDs for site, flight, inspection session, and camera; audit labels and create a held-out test split before model selection.
3. Run the validation-only confidence sweep; review per-class precision/recall, false negatives, false positives, localization overlays, and review workload. Decide the operating point from validation only.
4. Run unchanged final test evaluation after model selection. Report panel localization and registration/association separately from defect detection.
5. Compare grayscale YOLO, radiometric-only, and radiometric-plus-YOLO on the same calibrated thermal labels before enabling any hybrid strategy.

No training was run, no threshold was selected, no accuracy improvement is claimed, and no production model manifest was amended.
