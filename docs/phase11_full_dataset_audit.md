# Phase 11 Full Dataset Audit

**Status: IN PROGRESS.** This is a current inventory, not a full-dataset pass. Source data and all nine held-out test stations remain untouched.

## Verified source and crop artifacts

The official training source is `D:\SolarInspectData\phase7_2026-12-01\official_train\train`; earlier Phase 8 audits recorded all 12 source archive/image/annotation checks as passed. The pinned preprocessing checkout is `D:\SolarInspectTraining\repos\PVDataset`, revision `dcc12f74240eedfca02ce928e36467e36540873a`. Official settings are 512×512 crops, stride 448, edge aligned, original zero-window exclusion and COCO polygon clipping/translation retained. The upstream crop scripts refuse existing output directories; they do not offer safe tile-level resume.

| Station | Crop state at Phase 11 inspection | Independent crop audit |
|---|---|---|
| 009 | 6,264 JPEG tiles; COCO and upstream report present | Prior independent audit PASS; 16,697 source annotations covered, zero issues |
| 010 | 39,852 JPEG tiles; 251,966 COCO annotations; COCO/report present | PASS: 0 structural/geometry issues; 39,852 files checked; 251,966 annotations checked; max inverse polygon delta 0 |
| 012 | Previous root has 17,240 JPEG tiles without final COCO; fresh recovery root logged 5,772/105,732 tiles (5.46%) as of 22:55 IST | Previous output incomplete; fresh station in progress |
| 016 | No output | Not run |
| 017 | No output | Not run |
| 018 | No output | Not run |
| 019 | No output | Not run |
| 020 | No output | Not run |
| 021 | No output | Not run |
| 029 | No output | Not run |
| 033 | No output | Not run |
| 034 | No output | Not run |

Old container `dd92be1d2edaf51616d979ec3e67a1946e7171cdd9184dfdb0a69bd4386dd1f5` is absent. Its old log's `[17238/105732]` is historical progress only. Station 012's extant partial folder is preserved. A new isolated run is active in Docker container `solar-inspect-phase11-crop-recovery-v2` (container ID `ffcd5f771952fe2ec2fbb44f23b8c32588e332b2f0dd9cca902b926934b29b33`). It uses the official preprocessing image, the pinned local PVDataset checkout mounted read-only at `/opt/PVDataset`, verified training inputs mounted read-only at `/data/pvis10k`, and a fresh external output root at `D:\SolarInspectData\phase11_2026-12-03\official_crops_v2`. It runs stations 012, 016, 017, 018, 019, 020, 021, 029, 033, and 034 sequentially. No stale or incomplete station is labeled complete.

## Audit and recovery action

The station 010 independent auditor completed at `D:\SolarInspectTraining\reports\phase8_crop_geometry_audit_station_010.json`: 39,852 crop files, 251,966 crop annotations, zero issues, no missing/unlisted files, no duplicate IDs/names, zero raster area/bbox mismatches, and maximum polygon symmetric-difference area 0. Two source annotations (69930, 85054) had no retained crop; rerunning the pinned upstream crop rule confirmed both were filtered as `below_min_bbox_size` in each of their two intersecting windows. This matches the official cropper's >=5 px raster-bbox rule; they are not silently counted as retained. No invalid source examples were reported. The updated auditor decodes each source image once per contiguous source group, emits progress heartbeats, and compares per-patch annotation counts in linear time rather than rescanning all annotations for every crop. Focused auditor tests pass (3/3). Station 010's audited tree is copied into the fresh output root: 39,854/39,854 files and 39,852/39,852 tiles match counts; COCO SHA-256 `2b7d8c6291c8e39ce42481934839b1757f27e9b00cadca212b4dbb397420e644` and upstream report SHA-256 `12db83a2438015f835f2a551a7c572427f3ae12d62ddf4d38e15f1130ca08dfe` match the audited source. Station 009's original audit result remains external at `D:\SolarInspectTraining\reports\phase8_crop_geometry_audit_station_009.json`; its COCO, report and 6,264 images were copied to the new output root, with 6,266/6,266 files and matching COCO SHA-256 `e48c5ed1303bd2347823ea20642c08feac1f67437a8dbf4d13e3f28f067b0dc9`.

The fresh crop worker is container `solar-inspect-phase11-crop-recovery-v2` (`ffcd5f771952fe2ec2fbb44f23b8c32588e332b2f0dd9cca902b926934b29b33`). Its live Docker log is also followed to `D:\SolarInspectTraining\reports\phase11_crop_recovery.log` by logger PID 25984. The first monitor snapshot at `D:\SolarInspectTraining\reports\phase11_crop_monitor_20261203_224033.json` recorded 675/105,732 tiles. A later live log check at 22:53 IST recorded 4,886/105,732 (4.62%) and 75.32 GB free. Query the live container/log for current status; the doc count is a timestamped observation, not a completion result.

The source-image split inventory is frozen in `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v1.jsonl` (5,266 records; SHA-256 `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`). It derives assignments from all twelve training station COCO files only. This is not yet the crop lineage manifest; it intentionally precedes crop completion.

At inspection, D: had approximately 79.3 GiB free. The station outputs and estimated future crops are substantial. Any continuation must use a new output root, preserve the old root, recheck available space with a safety reserve, mount training sources read-only, and avoid all nine test stations. Do not run the upstream loop against the existing `official_crops_v1` tree.

No complete JSONL/SQLite/Parquet master lineage manifest exists yet. The repository builder `backend/training/build_pvis10k_crop_lineage_manifest.py` is designed to refuse incomplete station/audit inputs and must only run after all twelve audits pass. A single master manifest hash is therefore not available.

## Required completion gate

For each station, reconcile source IDs, crop IDs, files and COCO rows; decode every image; validate dimensions, geometry and raster masks; record clipping/filter dispositions; hash artifacts; then aggregate cross-station duplicate filenames and source lineage. Final acceptance requires 12/12 station crop completion, 12/12 zero-issue independent audit reports, exact file/COCO inventory agreement, and a verified master lineage manifest.
