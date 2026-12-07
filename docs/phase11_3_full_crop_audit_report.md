# Phase 11.3 full crop audit report

**Status: two stations certified; ten stations not yet certified.** Live snapshot 2026-12-04, approximately 11:2x IST. Audits must run after each station's `STATION_DONE` marker, never against a directory still receiving image files.

## Station matrix

| Station | State | Source images / annotations | Crop tiles / annotations | Independent audit | Recovery hash state |
|---|---|---:|---:|---|---|
| 009 | CERTIFIED | 58 / 16,697 | 6,264 / 39,891 | PASS, zero issues | 6,266/6,266 recovery files hash-match |
| 010 | CERTIFIED | 369 / 110,109 | 39,852 / 251,966 | PASS, zero issues | 39,854/39,854 recovery files hash-match |
| 012 | CROP_RUNNING | 979 / 450,500 | 40,728 so far / pending | Not run on partial output | N/A |
| 016 | SOURCE_VERIFIED | 327 / 99,373 | pending | pending | N/A |
| 017 | SOURCE_VERIFIED | 508 / 80,835 | pending | pending | N/A |
| 018 | SOURCE_VERIFIED | 224 / 34,709 | pending | pending | N/A |
| 019 | SOURCE_VERIFIED | 492 / 69,384 | pending | pending | N/A |
| 020 | SOURCE_VERIFIED | 527 / 96,650 | pending | pending | N/A |
| 021 | SOURCE_VERIFIED | 889 / 82,394 | pending | pending | N/A |
| 029 | SOURCE_VERIFIED | 289 / 41,691 | pending | pending | N/A |
| 033 | SOURCE_VERIFIED | 142 / 18,675 | pending | pending | N/A |
| 034 | SOURCE_VERIFIED | 462 / 477,524 | pending | pending | N/A |

The source-verified label is based on prior official archive/source checks. The sealed test stations were not accessed.

## Passing audit evidence for 009/010

The historical reports are `D:\SolarInspectTraining\reports\phase8_crop_geometry_audit_station_009.json` and `..._010.json`, independently produced by `backend/training/audit_pvis10k_crops.py` against their complete v1 crop trees. For each, there are zero missing/unlisted files, duplicate crop image/annotation IDs or filenames, invalid references, geometry issues, nonpositive masks, raster area/bbox mismatches, or patch annotation-count mismatches. Maximum polygon symmetric difference is zero. Station 009 has all 16,697 source annotations emitted; 010 emits 110,107 of 110,109, with only source IDs 69930 and 85054 excluded by the official below-minimum-bbox-size filter.

Phase 11.3 also ran a fresh independent station-009 audit directly against the recovery copy, with source station 009 data. Exact command:

```powershell
D:\SolarInspectTraining\venv\Scripts\python.exe backend\training\audit_pvis10k_crops.py --source-coco D:\SolarInspectData\phase7_2026-12-01\official_train\train\009\instances.json --source-image-dir D:\SolarInspectData\phase7_2026-12-01\official_train\train\009\images --crop-coco D:\SolarInspectData\phase11_2026-12-03\official_crops_v2\train-crop\009\instances.json --crop-image-dir D:\SolarInspectData\phase11_2026-12-03\official_crops_v2\train-crop\009\images --output D:\SolarInspectTraining\reports\phase11_3_crop_geometry_audit_station_009.json
```

Process exit code: 0. Output: 6,264 crop images; 39,891 annotations; 16,697/16,697 source annotations retained; issue count 0; maximum polygon delta 0.0. The previously completed station-010 audit output has `issue_count=0`; its original process exit code was not retained in the external report. It was not redundantly rerun because its audited file set was already completely hash-verified; a new Phase 11.3 hash comparison is running.

The final recovery trees were previously copied from those audited trees. A fresh full path-and-SHA-256 comparison completed into a new Phase 11.3 manifest, preserving the Phase 11.1 manifest. Summary: 46,120 files, zero mismatches; station 009 6,266/6,266 and station 010 39,854/39,854 verified. JSONL SHA-256 `267ab74c03cc5263e726e93b8ca2170f1d5887edc42aab13f89518fe69862f46`; summary JSON SHA-256 `fe1a5cc4aa42bfb7b6fe5e6965af6924a66d872d5875c496b448cc88a682caae`. Files: `D:\SolarInspectTraining\manifests\phase11_3_recovery_file_manifest.jsonl` and `.summary.json`.

After each queued station reaches `STATION_DONE`, audit using the matching original source COCO/images and recovery `instances.json`/`images`. Record command, exit code and JSON output; reconcile every unretained source annotation to the official report. Then update this matrix. `CROP_GENERATED` alone is not a pass. No audits were run on partial station 012 or queued stations.
