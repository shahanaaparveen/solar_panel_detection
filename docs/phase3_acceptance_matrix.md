# Solar Inspect Phase 3 acceptance matrix

**Status date:** 2026-12-01  
**Scope:** Public data acquisition, provenance, training and independent evaluation. This matrix is updated as work completes. A successful software test or a dataset author's metric does not count as Solar Inspect model accuracy.

| Requirement | Status | Evidence / remaining work |
| --- | --- | --- |
| Public data sources and reuse terms reviewed | PARTIAL | PVIS-10K, Zenodo thermal panels, Mendeley thermal hotspot, PVMD, InfraredSolarModules, DTU IRT, Roboflow aerial panels and PVEL-AD assessed; see [dataset acquisition report](phase3_dataset_acquisition.md). Some sources are restricted or license-incompatible. |
| Licensed RGB panel data acquired and verified | PASS | PVIS-10K CC BY 4.0 station archives 009/018/033/024 verified against publisher SHA-256. |
| Dataset group split and preparation reproducible | PASS | `backend/training/prepare_pvis10k.py`; train 009+018, validation 033, held-out publisher test 024. Split manifest checks disjoint station groups. |
| Full PVIS subset image/label quality audit | PASS | `backend/training/audit_yolo_dataset.py`: 508/508 images decoded, RGB 5280×3956; 90,847 boxes valid; no exact duplicates or split leakage. External audit JSON under the prepared dataset path. |
| RGB panel candidate training | PASS | Both 10-epoch YOLO11n CPU runs completed. The 640-pixel run's best validation mAP50 was 0.0920; the 896-pixel run's best was 0.1665 (epoch 9, mAP50:95 0.1036). The 896px checkpoint was selected using validation station 033 only; common evaluator mAP50=0.1604 and mAP50:95=0.0991. These are pilot metrics, not production evidence. |
| Validation-only operating threshold selected | COMPLETE FOR PILOT | Coarse plus fine validation-only sweep completed. Confidence 0.002 has the highest F1 among tested cutoffs 0.001, 0.002, 0.003, 0.004, 0.005, 0.01, 0.02, 0.05, 0.075, 0.10–0.50 (P=0.4258, R=0.2163, F1=0.2869; 5,449 FP / 14,635 FN). This remains a weak candidate and must not imply production readiness. Station 024 was not used for threshold selection. |
| RGB panel test evaluation | DIAGNOSTIC ONLY | Station 024 has 84 images/20,766 boxes: P=0.6181, R=0.6044, F1=0.6112, AP50=0.6098, AP50:95=0.3945; 7,755 FP and 8,214 FN. Exact reproduction matches metrics/counts in `D:\SolarInspectTraining\reports\pvis10k_panel_896_test_reproduction_station024.json`. It was used for visual error diagnosis and is excluded from the fresh final test. Evaluate untouched stations 004/005/006/013/022/028/030/031/032 only after frozen settings. |
| RGB panel model integrated and marked ready | BLOCKED | The pilot was evaluated but remains external. Production integration is blocked pending licensing, an approved deployment manifest/checkpoint, inference smoke checks and broader independent validation. Backend role remains `MODEL_UNAVAILABLE`. |
| Training framework licensing cleared for deployment | BLOCKED | Ultralytics states YOLO code and fine-tuned weights are AGPL-3.0 by default; the repository has no root license file. Pilot checkpoint stays evaluation-only pending compatible licensing. |
| RGB defect detector data/training | BLOCKED | No compatible, licensed, independently grouped RGB defect bounding-box dataset has been acquired. Image-level labels or thermal/NIR imagery are not substitutes. |
| Thermal defect detector data/training | BLOCKED | Available thermal sources are panel boxes, image-level classes, rendered imagery with unresolved lineage, or radiometric frames without detector boxes. |
| Mendeley thermal-hotspot dataset audit | PASS WITH LIMITATION | Full archive size and publisher SHA-256 match; ZIP CRC passed. All 5,000 PNGs decoded as 640×640 (4,931 RGBA, 69 RGB); exact duplicate count is zero. Split counts are 4,000/500/500 with 40/5/5 source sample groups and no cross-split group overlap. There are zero label files and no YAML/class map/annotation manifest, so it is unusable for detector training as delivered. Machine-readable report: `D:\SolarInspectData\phase3_2026-11-30\mendeley_uav_hotspot_v3\hotspot_dataset_yolo_audit.json`. |
| Model asset manifests/checkpoint deployment | BLOCKED | No role has completed onboarding. Keep all model roles unavailable until compatible assets and independent evidence exist. |
| Backend model readiness status | BLOCKED | `panel_detection`, `rgb_defect_detection`, and `thermal_defect_detection` remain `MODEL_UNAVAILABLE`; the pilot checkpoint is external and not registered. |
| Backend persistence and browser acceptance | PASS | `backend/.venv/Scripts/python.exe -m pytest -q -rs`: 68 passed, 1 skipped. `npm run test:e2e` with public PVIS RGB and Mendeley thermal image paths: 1 passed (33.8s); validates real multipart network uploads, persistent Mongo health, explicit unavailable-model outcomes, job-scoped inference/mapping/registration/report records, safe `UNREGISTERED` result for unrelated captures, and reload persistence. |
| Frontend quality checks | PASS | `npm run lint`, `npm run build`, and `npm audit --audit-level=moderate`: all pass; npm audit reports 0 vulnerabilities. |
| Production accuracy / 80% target claims | BLOCKED | The pilot test F1 is 0.6112 and below 0.80. It covers one station from the same city and does not support a production accuracy claim. |

## Commands used

```powershell
$py = 'C:\Users\kavin\AppData\Roaming\uv\python\cpython-3.11.15-windows-x86_64-none\python.exe'
$src = 'D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1'
$out = 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2'

# Prepare only publisher-verified station archives
Set-Location 'D:\Solar_Panel_Detection'
& $py backend\training\prepare_pvis10k.py --source $src --output $out

# Decode images, validate YOLO labels, duplicates and group leakage
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' backend\training\audit_yolo_dataset.py `
  --data $out --split-manifest "$out\split_manifest.json"

# Train the 640px and 896px panel candidates from backend/; test split is not passed to training.
Set-Location backend
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m training.train_panel_detection `
  --data "$out\data.yaml" --split-manifest "$out\split_manifest.json" `
  --pretrained 'D:\SolarInspectTraining\pretrained\yolo11n.pt' --imgsz 640 --batch 1 --epochs 10 --workers 0 `
  --device cpu --project 'D:\SolarInspectTraining\runs' --name pvis10k_panel_cpu_v1
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m training.train_panel_detection `
  --data "$out\data.yaml" --split-manifest "$out\split_manifest.json" `
  --pretrained 'D:\SolarInspectTraining\pretrained\yolo11n.pt' --imgsz 896 --batch 1 --epochs 10 --workers 0 `
  --device cpu --project 'D:\SolarInspectTraining\runs' --name pvis10k_panel_896_cpu_v1

# Evaluate validation station 033; selected checkpoint is 896px best.pt.
Set-Location 'D:\Solar_Panel_Detection'
$checkpoint = 'D:\SolarInspectTraining\runs\pvis10k_panel_896_cpu_v1\weights\best.pt'
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m backend.training.evaluate_pvis10k `
  --checkpoint $checkpoint --dataset $out --split val --confidence 0.25 --imgsz 896 --batch 4 `
  --output 'D:\SolarInspectTraining\reports\pvis10k_panel_896_validation.json'

# Frozen threshold 0.10 was selected on validation station 033. Station 024 is diagnostic only.
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m backend.training.evaluate_pvis10k `
  --checkpoint $checkpoint --dataset $out --split test --confidence 0.10 --imgsz 896 --batch 4 `
  --output 'D:\SolarInspectTraining\reports\pvis10k_panel_896_test.json'

# Real-file browser acceptance run (paths point to public RGB and thermal images).
$env:SOLAR_E2E_RGB_PATH = 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2\images\train\DJI_20250724103227_0034_V.jpg'
$env:SOLAR_E2E_THERMAL_PATH = 'D:\SolarInspectData\phase3_2026-11-30\expanded\hotspot_raw_samples\hotspot_raw_samples\Sample_02.png'
npm run test:e2e
```

Backend tests: `backend\.venv\Scripts\python.exe -m pytest -q -rs`. Frontend checks: `npm run lint`, `npm run build`, `npm audit --audit-level=moderate`. External datasets and training artifacts are outside Git under `D:\SolarInspectData\phase3_2026-11-30` and `D:\SolarInspectTraining`.
