# Phase 8 full crop generation and audit

**Status: RUNNING; station 009 crop and independent audit passed, station 010 crop generation completed and its independent audit is running, station 012 crop generation is active.** This report is intentionally a live status document; a directory is not a completion marker. Full dataset acceptance requires both official crop artifacts, per-station output counts, and an independent audit report with zero structural/geometry issues.

## Source and scope

- Dataset: PVIS-10K v1.0.0 official training split only.
- Source archive verification: 12/12 stations independently verified/extracted; 5,266 RGB images and 1,578,541 source annotations.
- Source COCO and raster geometry audit: PASS; no duplicate IDs, unresolved references, category mismatches, invalid/nonfinite/out-of-image rings, empty masks, rasterized area/bbox disagreements, or image decode/dimension errors.
- Official PVDataset revision: `dcc12f74240eedfca02ce928e36467e36540873a`.
- Crop image rule: 512×512, stride 448, edge-aligned last window, default >=60% zero-valued pixel exclusion unchanged.
- COCO crop rule: polygon/window intersection and local coordinate translation; source annotation/image identity retained; COCO mask area/bbox rasterized; crop instances with raster bbox width OR height below 5 px filtered by the upstream script.
- Official test station directories were not mounted in this run.

## Active process

The original container is `dd92be1d2eda` (`solar-inspect-pvis-preprocess:phase8`), started `2026-12-02T15:01:07Z`, running `bash /run_phase8_crops.sh`; crop loop is sequential, station order: 009, 010, 012, 016, 017, 018, 019, 020, 021, 029, 033, 034. At 2026-12-02T17:14:42Z it completed station 010 and started 012. The latest monitor snapshot at 17:54:25Z observed official `preprocess/crop.py` generating station 012 image tiles; the last progress line was 12,034/105,732 (11.38%), with 12,122 JPEGs present during the snapshot scan. Do not stop or duplicate it.

- Output: `D:\SolarInspectData\phase8_2026-12-02\official_crops_v1\train-crop`.
- Log: `D:\SolarInspectTraining\reports\phase8_full_crop_run.log`.
- Structured monitor: `D:\SolarInspectTraining\reports\phase8_crop_monitoring_snapshot.json` (refresh with `backend/training/monitor_pvis10k_crop_run.py`).
- Crop-output root is outside the Git repository. Source tree is mounted read-only.

## Per-station monitoring snapshot

| Station | Start UTC | Completion UTC | Crop tiles | Crop annotations | Output size | Crop state | Independent audit |
|---|---|---|---:|---:|---:|---|---|
| 009 | 2026-12-02 15:01:08 | 2026-12-02 15:22:04 | 6,264 | 39,891 | ~0.57 GB | CROP_COMPLETE | PASS: 16,697/16,697 source annotations retained; zero issues; max polygon delta 0 |
| 010 | 2026-12-02 15:22:04 | 2026-12-02 17:14:42 | 39,852 | 251,966 | 3,071,026,016 bytes | CROP_COMPLETE_AUDIT_PENDING (audit running since 17:18:19Z) | Running |
| 012 | 2026-12-02 17:14:42 | — | 12,122 JPEGs present; last log progress 12,034/105,732 (11.38%) | — | 1,049,716,122 bytes at 17:54:25Z | IN_PROGRESS | Pending |
| 016, 017, 018, 019, 020, 021, 029, 033, 034 | — | — | — | — | — | NOT_STARTED | Pending |

Station 009 official report: 6,264 expected image windows; 39,891 retained crop annotations; 2,139 empty annotation tiles; 393 no-intersection events; 768 below-minimum bbox filters; 118 zero-pixel mask events; 0 missing crop tiles; 0 extra tile files; 0 invalid source instances. The independent audit at `D:\SolarInspectTraining\reports\phase8_crop_geometry_audit_station_009.json` verifies all 16,697 source annotations appear at least once and reports 0 duplicate crop image IDs, annotation IDs or filenames; 0 missing/unlisted files; 0 annotation count mismatches; 0 raster area/bbox mismatches; 0 issues; and maximum inverse-coordinate symmetric difference 0. The tiny/zero dispositions are upstream-reported and not relabelled as retained source objects. The 171-annotation one-image pilot is a separate sample and its counts are not used as whole-station totals.

The [latest monitor JSON](D:/SolarInspectTraining/reports/phase8_crop_monitoring_snapshot.json) records per-station start/completion markers, image/COCO/report existence, actual tile/annotation counts, output bytes, independent audit state, processing errors, Docker state and free drive space. Completion is accepted only when the log marker, upstream report and actual files agree. `AUDIT_PASS` additionally requires an independent audit report with zero issues.

## Disk safety estimate

All 5,266 source images are 5,280×3,956; up to 568,728 candidate tiles (108/image) before any zero-window exclusions. Station 009's 6,264 JPEG tiles occupy 588,802,608 bytes (91.79 KB/tile). At the 2026-12-02T17:54:25Z monitor snapshot, station 010 had 39,852 crop images and 251,966 annotations; station 012 had 12,122 JPEGs on disk. D: had 80.58 GiB free; the monitor estimated 40,165,411,771 JPEG bytes remaining and 33,472,418,885 bytes free after remaining crops plus 12 GiB reserved for checkpoints/logs and audits/manifests. No preprocessing temporary files were present. The official `AnnotationWriter` writes `.annotations.tmp` and `.coco.tmp` beside each station's output JSON on D:, so such files would count against D: and appear in the monitor. Docker `/tmp` is not the crop writer's scratch volume. Recheck free space and temp-file sizes during the run.

## Independent audit protocol

After each station's `STATION_DONE` marker appears, run `backend/training/audit_pvis10k_crops.py` using that station's original COCO/images and generated COCO/images. It checks crop/source identity, source annotation/category/`iscrowd` links, image dimensions/decode, every image tile against its original source window, inverse coordinate geometry, in-crop polygon bounds, positive rasterized area/bbox, patch counts, unique crop image/annotation IDs and filenames, and actual-vs-listed files. Record full command and JSON result; reconcile every omitted source annotation to the upstream report's named dispositions.

At full completion, aggregate all per-station reports, verify cross-station filename collisions, hash crop files and COCO JSONs, and review a stratified visual sample across all stations including edge, clipped, multipart, tiny/filtered and empty-window cases. Do not train until this report's station table is 12/12 complete and every accepted audit passes.

Station 010's independent audit was launched at `2026-12-02T17:18:19Z` while the original crop container continued station 012. It was still CPU-active and had not written a result at the 17:54:25Z monitor snapshot; its running command is:

```powershell
D:\SolarInspectTraining\venv\Scripts\python.exe backend\training\audit_pvis10k_crops.py `
  --source-coco D:\SolarInspectData\phase7_2026-12-01\official_train\train\010\instances.json `
  --source-image-dir D:\SolarInspectData\phase7_2026-12-01\official_train\train\010\images `
  --crop-coco D:\SolarInspectData\phase8_2026-12-02\official_crops_v1\train-crop\010\instances.json `
  --crop-image-dir D:\SolarInspectData\phase8_2026-12-02\official_crops_v1\train-crop\010\images `
  --output D:\SolarInspectTraining\reports\phase8_crop_geometry_audit_station_010.json
```

The report is external to Git. It is not counted as a pass until the process exits and the resulting JSON reports zero issues.

The official cropper intentionally emits clipped copies of a source instance into multiple overlapping training windows. These are distinguishable by `source_annotation_id` plus source image and window; they are not relabelled as different original panels. The official large-image prediction stitcher handles prediction overlap at inference. No test data or predictions are involved here.
