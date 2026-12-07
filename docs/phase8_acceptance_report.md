# Phase 8.3 acceptance report

**Overall: PARTIAL.** The original crop job is running without interruption. Station 009 crop generation and independent audit passed. Station 010 crop generation finished; its independent audit remains active. Station 012 is generating. Remaining station crops, audits, master lineage, and representative visual review are incomplete. The host has no CUDA GPU, so model training and downstream model claims remain blocked.

| ID | Acceptance | Status | Actual evidence |
|---|---|---|---|
| A | Existing crop process completed without interruption | PARTIAL | Original container `dd92be1d2eda` is still running; station 012 is active. |
| B | All twelve station crop outputs complete | PARTIAL | 009 and 010 complete; 012 active; nine stations not started. |
| C | All twelve independent crop audits passed | PARTIAL | 009 passes; 010 audit is running; remaining audits pending. |
| D | Duplicate and missing crop checks passed | PARTIAL | 009 reports zero duplicate/missing/unlisted crop files; other stations pending. |
| E | Polygon and raster consistency passed | PARTIAL | Source audits, pilot and station 009 pass; station 010 audit not returned and other crops pending. |
| F | Source-to-crop lineage verified | PARTIAL | 009 lineage audit passes; 010 audit is running; full v2 manifest not generated. |
| G | Twelve-station visual audit completed | PARTIAL | One pilot overlay exists; representative twelve-station sample has not been generated or inspected. |
| H | Master dataset manifest generated | PARTIAL | Manifest v2 builder and schema are implemented and tested; output awaits all twelve zero-issue audits. |
| I | Train/validation isolation verified | PARTIAL | Station-disjoint split is documented (fit 009/018; validation 033); all-crop hashes are pending. |
| J | Official COCO structure validated | PARTIAL | Source COCO and station 009 crop COCO audited; remaining generated crop COCO audits pending. |
| K | Official Mask R-CNN configuration validated | PASS | Pinned upstream config and nested 12-station dataset paths inspected and documented. |
| L | Linux/CUDA environment verified | BLOCKED | Host is CPU-only; CUDA container and compiled MMCV operator preflight have not run. |
| M | Genuine Mask R-CNN training completed | BLOCKED | No compatible GPU and crop acceptance is incomplete. |
| N | Checkpoint saved and hash verified | BLOCKED | No trained checkpoint exists. |
| O | Genuine validation predictions generated | BLOCKED | No trained checkpoint or genuine masks exist. |
| P | Segmentation metrics measured | BLOCKED | No genuine validation inference or metric results exist. |
| Q | Solar Inspect mapping consumes genuine predictions | BLOCKED | No genuine model predictions exist for integration. |
| R | Final held-out evaluation after freeze | BLOCKED | Nine official test stations remain sealed; no candidate is frozen. |
| S | ≥80% target independently achieved | BLOCKED / NOT CLAIMED | No trained candidate or independent evaluation supports an accuracy claim. |

## Source and crop evidence

All 12 official training archives and extracted trees pass source size/SHA-256, ZIP/content, COCO, polygon and image-decode audits. Source audits cover 5,266 images and 1,578,541 annotations. Seven reviewed near-duplicate candidates are within-station adjacent frames; no reviewed pair crosses the provisional fit/validation split. The crop container mounts only the verified training source tree read-only; test stations were not mounted.

The live JSON monitor is `D:\SolarInspectTraining\reports\phase8_crop_monitoring_snapshot.json`; raw log is `D:\SolarInspectTraining\reports\phase8_full_crop_run.log`. At the 2026-12-02T17:54:25Z snapshot, the container remained running, station 012 had 12,122 JPEGs on disk and the latest log progress was 12,034/105,732 (11.38%). D: had 80.58 GiB free; estimated remaining crop JPEG data was 40,165,411,771 bytes, leaving 33,472,418,885 bytes after the monitor's 12 GiB reserve. No temp files were present.

Station 009 completed at 15:22:04Z with 6,264 tiles and 39,891 crop annotations. Its audit verified all 16,697 source annotations represented and reported zero issues, duplicate IDs/files, missing/unlisted files, raster area/bbox mismatches, or inverse-coordinate polygon delta. Station 010 completed at 17:14:42Z with 39,852 tiles and 251,966 crop annotations; upstream report counts 110,109 source annotations, 13,028 empty tiles, 6,093 no-intersection events, 5,782 below-minimum-bbox filters, 884 zero-pixel masks and no extra/missing examples. Its independent audit began at 17:18:19Z and is still active; no exit code or audit result is available.

## Manifest and visual review

The v2 lineage builder now pairs each crop annotation directly with its source annotation, references original/transformed geometry via source/crop COCO hashes and IDs, captures preprocessing/audit/report hashes, checks all twelve audit reports and refuses to overwrite outputs. Its test passes. It has not run on the incomplete crop tree. See [full lineage audit](phase8_full_lineage_audit.md), [training lineage](phase8_training_lineage_report.md), [stratified visual audit](phase8_stratified_visual_audit.md), and [master dataset readiness](phase8_master_dataset_readiness.md).

## Tests run in this continuation

```powershell
D:\SolarInspectTraining\venv\Scripts\python.exe -m pytest `
  backend\tests\test_pvis10k_archive_verification.py `
  backend\tests\test_pvis10k_annotation_audit.py `
  backend\tests\test_pvis10k_image_audit.py `
  backend\tests\test_pvis10k_crop_lineage_manifest.py `
  backend\tests\test_pvis10k_crop_audit.py `
  backend\tests\test_polygon_pipeline.py `
  backend\tests\test_segmentation_contract.py
```

Result: **41 passed, 1 pycocotools/NumPy deprecation warning**. The tests cover archive, source COCO/image/crop audits, manifest pairing/split assignment, rejection of a failing station audit, polygon rasterization, geometry and segmentation contracts. `py_compile` passed for the manifest builder. `git diff --check` was run after the current changes; it reported only existing LF-to-CRLF warnings. The training-data loader was not run because MMDetection/compiled MMCV is not available in the verified Linux/CUDA environment. Full application, frontend and Playwright suites were not rerun because application code was not changed in this phase.
