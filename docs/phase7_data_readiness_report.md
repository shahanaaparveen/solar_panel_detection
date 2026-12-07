# Phase 7 PVIS-10K data readiness

**Status: BLOCKED for a complete official training run.** I rechecked the local publisher manifests, source archives, existing prepared data, official split, the Phase 6 test download process, and the official PVDataset checkout.

## Official partition and local availability

The local publisher release identifies twelve Ningbo training stations and ten official test stations. Station 024 is an already-used diagnostic station; the reserved final test set is 004/005/006/013/022/028/030/031/032. The official benchmark uses site-disjoint fitting and validation for preliminary schedule selection, then fits its fixed ten-epoch recipe on all twelve training stations. Its source images are undistorted JPEG and annotations are station COCO `instances.json` with polygon segmentations, one `pv_panel` category. See the [official split and annotation description](https://github.com/plzhang1998/PVDataset) and [benchmark protocol](https://github.com/plzhang1998/PVDataset/blob/main/docs/BENCHMARK.md).

| Train station | Images | Instances | Publisher ZIP bytes | Local ZIP | Audit |
|---|---:|---:|---:|---|---|
| 009 | 58 | 16,697 | 201,375,386 | Present | SHA-256, ZIP CRC and annotations pass |
| 010 | 369 | 110,109 | 1,038,587,556 | Transfer active | Pending archive verification |
| 012 | 979 | 450,500 | 3,345,852,214 | Transfer active | Pending archive verification |
| 016 | 327 | 99,373 | 910,567,706 | Transfer active | Pending archive verification |
| 017 | 508 | 80,835 | 1,372,120,727 | Transfer active | Pending archive verification |
| 018 | 224 | 34,709 | 576,581,875 | Present | SHA-256, ZIP CRC and annotations pass |
| 019 | 492 | 69,384 | 1,421,676,872 | Transfer active | Pending archive verification |
| 020 | 527 | 96,650 | 1,438,822,254 | Transfer active | Pending archive verification |
| 021 | 889 | 82,394 | 2,477,423,858 | Transfer active | Pending archive verification |
| 029 | 289 | 41,691 | 830,881,450 | Transfer active | Pending archive verification |
| 033 | 142 | 18,675 | 392,372,468 | Present | SHA-256, ZIP CRC and annotations pass |
| 034 | 462 | 477,524 | 1,525,437,504 | Transfer active | Pending archive verification |
| **Total** | **5,266** | **1,578,541** | **15,531,699,870** | **3/12 fully verified; 9 downloading** | **14,361,370,141 bytes pending archive verification** |

The three previously available source archives contain **424 images and 70,081 annotations**. The read-only annotation audit independently checked their publisher SHA-256, ZIP CRC, category, annotation IDs, image references, polygons and boxes; it found zero malformed annotations. The external machine-readable initial inventory and hashes are at `D:\SolarInspectTraining\reports\phase7_training_dataset_manifest.json`; the per-archive audit is at `D:\SolarInspectTraining\reports\phase7_available_train_archive_audit.json`.

The existing exploratory box-detector subset keeps stations 009/018 for fitting and station 033 for validation. That is site-disjoint; station 033 has been used for prior YOLO threshold exploration and is not a fresh holdout for that box model. Station 024 was used for diagnostics and is excluded from final evaluation. The nine reserved test stations have not been used for training or tuning. The existing prepared YOLO labels are bounding boxes only; use the original COCO source polygons for any segmentation training.

The prior pilot image audit decoded 508 images (the three training stations plus diagnostic station 024), found one image size (5280×3956), zero exact duplicate-hash groups and zero cross-split exact duplicates. It did not measure perceptual near-duplicates. No crops or augmented images were found that would complete the official segmentation `train-crop` layout.

## Acquisition and seal

All nine final held-out archives (004/005/006/013/022/028/030/031/032) now independently pass the publisher-size, SHA-256, ZIP CRC, station-content, annotation-reference and extraction-file checks. The final per-station report and extracted file sidecars are under `D:\SolarInspectTraining\reports\phase7_archive_verification_final.json` and `D:\SolarInspectData\phase4_2026-12-01\official_test\manifests\`. The earlier held-out downloader exited naturally after all ranges completed. No test images or annotations were examined for predictions.

The nine missing training archives are now downloading from the official [PVIS-10K v1.0.0 Zenodo release](https://doi.org/10.5281/zenodo.23886365) into the separate root `D:\SolarInspectData\phase7_2026-12-01\official_train`; the test-data tree remains isolated. The range-resume command verifies expected size, publisher SHA-256 and ZIP CRC before publishing each archive. Content and extracted files still require the archive verifier after transfer completion. Do not treat partial ranges or just-assembled ZIPs as training-ready.

## Readiness decision

Current data can support a small station-disjoint *exploratory* segmentation experiment after polygon-preserving crop preparation, but it cannot reproduce the official 12-station baseline. The required nine training archives and official crop tree are missing. No final independent evaluation is permitted until all nine held-out archives verify and a model, checkpoint and evaluation configuration are frozen.
