# Phase 7 acceptance report

**Overall: BLOCKED for the first genuine instance-segmentation model.** The current working tree and data were re-inspected; existing work was preserved. No commit, push, reset or clean was performed. The held-out downloader completed; one separate training-only acquisition is now active.

| ID | Acceptance | Status | Evidence |
|---|---|---|---|
| A | Nine held-out archives fully verified | **PASS** | 9/9 passed publisher-size, SHA-256, ZIP CRC, internal station/content/count, and extraction-file hash verification. |
| B | Official station splits documented | **PASS** | Publisher manifest documents 12 train stations and 10 test stations; 024 is diagnostic-only, final nine are reserved. |
| C | Complete training dataset | **BLOCKED** | 3/12 source archives were verified at audit time; the other 9 (14,361,370,141 bytes; 4,842 images; 1,508,460 instances) are now downloading separately. Training preparation awaits transfer and content verification. |
| D | Training/validation leakage checked | **PARTIAL** | Existing pilot uses station-disjoint 009/018 fitting and 033 validation; exact duplicate-hash count is zero in the 508-image pilot audit. Full 12-station crop lineage is unavailable. |
| E | Linux/CUDA environment verified | **BLOCKED** | Current host is CPU-only; container and CUDA operators were not run. |
| F | Official segmentation baseline reproduced | **BLOCKED** | No GPU and no complete source/crop data. |
| G | Genuine segmentation checkpoint produced | **BLOCKED** | No segmentation checkpoint exists. Local YOLO pilot is `detect`, not `segment`. |
| H | Checkpoint checksum verified | **BLOCKED** | No segmentation checkpoint to hash. |
| I | Genuine validation mask predictions | **BLOCKED** | No segmentation weights/predictions. |
| J | Large-image inference evaluated | **BLOCKED** | No segmentation model to benchmark. |
| K | Cross-tile merging validated | **PARTIAL** | Phase 6 synthetic geometry tests pass; no real model outputs. |
| L | Real masks integrate with multi-polygon geometry | **PARTIAL** | Software contract tested synthetically; no real masks. |
| M | Real geometry persists in MongoDB | **BLOCKED** | MongoDB persistence was E2E-tested for degraded model-unavailable jobs, not model geometry. |
| N | Real panel mapping succeeds | **BLOCKED** | No genuine prediction available. |
| O | Frontend displays actual segmentation output | **BLOCKED** | Frontend correctly shows unavailable/degraded state; no real masks exist to display. |
| P | Validation metrics independently reproduced | **BLOCKED** | No segmentation candidate or mask predictions. |
| Q | Candidate configuration frozen | **BLOCKED** | No trained candidate. |
| R | Final nine-station evaluation completed | **BLOCKED** | Test set remains sealed; no frozen model exists. |
| S | ≥80% target achieved | **NOT CLAIMED** | No Phase 7 segmentation metric exists. |
| T | Licensing and production readiness assessed | **PARTIAL** | Dataset/repository and framework licenses are documented; exact pretrained-weight provenance is unresolved, and no model is approved for production. |

## Executed in this phase

- Re-inspected branch `feature/solar-inspect-release-integration`, tracked/untracked changes, downloader processes and transfer inventory.
- Completed the held-out download naturally and verified/extracted all 9 test stations. The final archive report is `D:\SolarInspectTraining\reports\phase7_archive_verification_final.json`.
- Started one training-only download for missing stations 010/012/016/017/019/020/021/029/034 under `D:\SolarInspectData\phase7_2026-12-01\official_train`, after the held-out downloader had exited. It does not write into the sealed test root.
- Training acquisition command: `D:\SolarInspectTraining\venv\Scripts\python.exe backend\training\resume_pvis10k_download.py --publisher-manifest D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv --download-root D:\SolarInspectData\phase7_2026-12-01\official_train --split train --stations 010 012 016 017 019 020 021 029 034 --station-workers 3 --range-workers 6`. Latest transfer-only snapshot: **36/218 ranges, 2,415,919,104 bytes**; no training ZIP is yet accepted until full verification.
- Verified locally available training archives 009/018/033 against publisher SHA-256 and ZIP CRC; audited 424 images / 70,081 annotations with zero malformed annotations. See external manifest `D:\SolarInspectTraining\reports\phase7_training_dataset_manifest.json` and audit `D:\SolarInspectTraining\reports\phase7_available_train_archive_audit.json`.
- Rechecked host: PyTorch 2.11.0+cpu, zero CUDA devices, no `nvcc`, no `nvidia-smi`.
- Loaded the existing `best.pt` in the training venv and confirmed task `detect`; SHA-256 `86e4b98fbce4e07fa3ed59b3f844fa058de1fd253f9655a4db9c96a43e097b97`.
- Added publisher-split-aware download selection and a guard requiring training archives to use a root separate from held-out data. The focused downloader/geometry tests pass.
- Extended the archive verifier to select train or test splits while retaining station-prefix checks and split-specific extraction paths; a synthetic test verifies the train prefix and sidecar.
- Did not launch training, model inference, held-out prediction evaluation or paid infrastructure. No competing downloader remains active.

## Validation commands run

- `D:\SolarInspectTraining\venv\Scripts\python.exe -m pytest -q backend\tests\test_resumable_pvis10k_downloader.py backend\tests\test_pvis10k_archive_verification.py backend\tests\test_segmentation_contract.py backend\tests\test_polygon_pipeline.py` → **35 passed, 1 pycocotools/NumPy deprecation warning**.
- `backend\.venv\Scripts\python.exe -m pytest -q -rs` → **102 passed, 2 skipped** (gitignored thermal checkpoint; application venv has no pycocotools).
- `npm run lint` and `npm run build` → **PASS**.
- `npm audit --audit-level=moderate` → **0 vulnerabilities**.
- `npm run test:e2e` → **1 passed**; browser upload, degraded/model-unavailable state, Mongo persistence, job isolation, mapping/registration, incomplete report and reload.
- `git diff --check` → **PASS**, with existing CRLF normalization warnings.
- Available-train annotation audit command: `D:\SolarInspectTraining\venv\Scripts\python.exe backend\training\audit_pvis10k_annotations.py --source D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1 --archives PVDataset_train_009.zip PVDataset_train_018.zip PVDataset_train_033.zip --output D:\SolarInspectTraining\reports\phase7_available_train_archive_audit.json`.
- Full held-out verifier command: `D:\SolarInspectTraining\venv\Scripts\python.exe backend\training\verify_pvis10k_archives.py --publisher-manifest D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv --download-root D:\SolarInspectData\phase4_2026-12-01\official_test --output D:\SolarInspectTraining\reports\phase7_archive_verification.json`. It verified stations 005/006/013/022/028/030/031/032; station 004 was finished and independently verified by invoking the same `verify_station` implementation against publisher manifest row 004. `phase7_archive_verification_final.json` records the combined 9/9 result.
- Future separate training verification: `D:\SolarInspectTraining\venv\Scripts\python.exe backend\training\verify_pvis10k_archives.py --publisher-manifest D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1\archive_manifest.csv --download-root D:\SolarInspectData\phase7_2026-12-01\official_train --split train --stations 010 012 016 017 019 020 021 029 034 --output D:\SolarInspectTraining\reports\phase7_training_archive_verification.json` (run after these nine downloads finish; the three already verified source archives remain in their original source root).

The actual dataset, hardware and experiment limits are detailed in [Phase 7 data readiness](phase7_data_readiness_report.md), [GPU training status](phase7_gpu_training_report.md), and the training, validation, inference and mapping reports in this directory.
