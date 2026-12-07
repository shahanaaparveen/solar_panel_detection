# Phase 4 acceptance report

**Date:** 2026-12-01  
**Working tree:** `D:\Solar_Panel_Detection`, branch `feature/solar-inspect-release-integration`  
**Preservation:** existing changes retained; no reset, discard, commit or push performed. Dataset archives, checkpoints and generated overlays remain outside Git unless explicitly noted.

## Acceptance matrix

| Requirement | Status | Evidence / remaining work |
|---|---|---|
| Reproduce previous pilot before changing model | **PASS** | New report `D:\SolarInspectTraining\reports\pvis10k_panel_896_test_reproduction_station024.json`; metrics and counts match the prior report exactly. No checkpoint weights were changed. |
| Audit PVIS annotation semantics and conversion | **PARTIAL** | Added a read-only ZIP/COCO audit tool and report for the four available archives. 90,847 annotations; zero malformed annotations; bbox/polygon envelope outliers >1 px range from 4.01% to 11.38% by station. Nine final-test archives still require full audit. Existing YOLO converter drops polygons, so its pilot is box-only. |
| Actual-image FP/FN review | **PARTIAL** | Added a diagnostic overlay sheet from station 024. Reviewed examples show localization/instance-separation errors around dense arrays; bright reflections occur in several missed examples, but causality is not established. Broader reviewed sample and train/validation-driven remediation remain. |
| Fresh independent final test on stations 004/005/006/013/022/028/030/031/032 | **IN PROGRESS / NOT ACCEPTED** | Download started from official Zenodo range endpoint. Each archive must match the official SHA-256, pass ZIP CRC, extract, and be prepared with station provenance before final evaluation. Station 024 is excluded from this final result. |
| Train/evaluate Mask R-CNN, HTC, SOLOv2, Mask2Former | **BLOCKED** | No segmentation checkpoints. Current host uses CPU-only PyTorch 2.11.0; CUDA unavailable; MMCV, MMEngine and MMDetection absent. Official authors used Linux, compatible MMCV/CUDA and two A800 GPUs. Configs/source inspected; no substitute metrics claimed. |
| Compare tiled and full-image inference | **NOT RUN** | The official 512/448 mask-tile stitch path requires the missing MMDetection environment and segmentation checkpoints. No YOLO tile comparison is being presented as equivalent. |
| SAM 3 comparison | **BLOCKED** | No checkpoint, separate framework/license setup or compatible CUDA/Linux environment. Official source does not include a usable pretrained checkpoint. |
| Framework/dataset license decision | **DOCUMENTED, OWNER DECISION PENDING** | Technical inventory in `model_framework_license_decision.md`. Ultralytics pilot defaults to AGPL-3.0; no proprietary deployment rights asserted. Verify exact weights and third-party notices before distribution. |
| RGB defect data plan | **PASS AS PLAN; MODEL BLOCKED** | `rgb_defect_data_collection_plan.md`; PVIS is not a defect dataset. Need labeled, site-disjoint expert-reviewed data. |
| Thermal data plan | **PASS AS PLAN; MODEL BLOCKED** | `thermal_annotation_plan.md`; current public hotspot archive has no usable localization labels/radiometry contract for detector training. |
| Production model readiness | **NOT READY** | All three production AI roles remain `MODEL_UNAVAILABLE`. No accuracy or model readiness claim is made. |

## Software regression checks

| Command | Result |
|---|---|
| `backend\.venv\Scripts\python.exe -m pytest -q -rs` | **68 passed, 1 skipped** in 11.94s; skip requires gitignored `thermal_defects.pt`. |
| `npm run lint` | **PASS** |
| `npm run build` | **PASS** (Vite 8.4.0) |
| `npm audit --audit-level=moderate` | **PASS**, 0 vulnerabilities |
| `npm run test:e2e` | **1 passed** in 13.8s; Playwright browser performed real-file uploads and exercised degraded analysis, mapping, registration and incomplete report persistence. |
| `git diff --check` | **PASS**, with existing CRLF normalization warnings only. |

The E2E result establishes application behavior and persistence for the exercised workflows; it does not establish AI accuracy. No dedicated frontend unit-test script is configured; browser E2E is the frontend test entry point.

## Reproduced baseline

| Split and role | Images / GT | P | R | F1 | AP50 | AP50:95 | FP / FN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Station 033, validation, threshold 0.10 | 142 / 18,675 | 0.8245 | 0.0440 | 0.0836 | 0.1604 | 0.0992 | 175 / 17,853 |
| Station 024, previously seen diagnostic, threshold 0.10 | 84 / 20,766 | 0.6181 | 0.6044 | 0.6112 | 0.6098 | 0.3945 | 7,755 / 8,214 |

The checkpoint is the 10-epoch YOLO11n pilot at 896 px, CPU, SHA-256 `86e4b98fbce4e07fa3ed59b3f844fa058de1fd253f9655a4db9c96a43e097b97`. Validation-only coarse and fine sweeps are complete; 0.002 has the highest F1 among tested cutoffs (0.2869, P 0.4258, R 0.2163, 5,449 FP / 14,635 FN). This cutoff is frozen as the candidate for a future untouched-site diagnostic, but its accuracy is still inadequate. Station 024 reproduced with identical metrics/counts at the historical 0.10 cutoff and mean latency 815.6 ms/image. The model predicts boxes, not masks; this is not a segmentation benchmark.

The reproduced external JSON SHA-256 is `67c20b8bc55706be49749cdaf55b0eb53e72242e4cb65c8a8d602f554e3c264c`. The initial four-archive annotation report SHA-256 is `971bd632c1fe35aa3e2c5a9a836803ecb3e19fca385a8d0913df6397b5a98700`.

The saved coarse validation sweep SHA-256 is `beb19e0fe645df0008335a9760c2bf21dd376a102267de6200be731cb5e73703`; fine sweep SHA-256 is `0e7ff7030888aaca2d939ba09cb214d6953ada58150e7efe3b9040b06d8db548`.

## Commands run

```powershell
# Resumable downloader: verifies each station against the publisher SHA256 and ZIP CRC before extraction
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' `
  'D:\SolarInspectData\phase4_2026-12-01\download_official_test_stations.py'

# Reproduce the prior diagnostic without overwriting its report
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m backend.training.evaluate_pvis10k `
  --checkpoint 'D:\SolarInspectTraining\runs\pvis10k_panel_896_cpu_v1\weights\best.pt' `
  --dataset 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2' `
  --split test --imgsz 896 --batch 4 --confidence 0.10 `
  --output 'D:\SolarInspectTraining\reports\pvis10k_panel_896_test_reproduction_station024.json'

# Audit the source COCO annotations without editing source archives
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' `
  backend\training\audit_pvis10k_annotations.py `
  --source 'D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1' `
  --archives PVDataset_train_009.zip PVDataset_train_018.zip PVDataset_train_033.zip PVDataset_test_024.zip `
  --output 'D:\SolarInspectTraining\reports\pvis10k_annotation_audit_phase4_initial.json'

# Reproduce threshold calibration from saved station-033 predictions only
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m backend.training.calibrate_pvis10k_confidence `
  --validation-report 'D:\SolarInspectTraining\reports\pvis10k_panel_896_validation.json' `
  --dataset 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2' `
  --thresholds 0.001 0.005 0.01 0.02 0.05 0.075 `
  --output 'D:\SolarInspectTraining\reports\pvis10k_panel_896_validation_low_confidence_sweep_reproduction.json'

# Inspect host framework support (expected missing packages in this environment)
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -c "import torch; print(torch.__version__, torch.cuda.is_available()); import mmcv, mmengine, mmdet"
```

The last command is an environment probe and fails at the first missing OpenMMLab import; it is not a model experiment. At the last progress check, eight 64 MiB range chunks (512 MiB total) had completed and no archive had yet passed full SHA-256/CRC verification; the downloader is resumable and remains outside the repository.

## External blockers

1. Finish and hash-verify all nine untouched official test archives (4,715 images, 1,917,368 objects, 15,526,353,094 compressed bytes per the publisher manifest), then prepare provenance and run the frozen box-pilot evaluation as a diagnostic only. Do not use results to tune. At the last check, 512 MiB of range chunks had downloaded; no archive is yet accepted or extracted as verified.
2. A compatible Linux/CUDA/MMCV host and independent GPU budget are required for the official supervised instance-segmentation benchmark. Matching the authors' compute is needed for a directly comparable reproduction.
3. SAM 3 requires its separately licensed official checkpoint and compatible environment.
4. RGB and thermal defect roles require licensed, expert-labeled, independent site-disjoint datasets and annotation QA.
5. Project owner must resolve Ultralytics licensing before distributing or deploying the pilot.
