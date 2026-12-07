# Phase 8.3 full source-to-crop lineage audit

**Status: PARTIAL; manifest schema and guarded builder are implemented, but a twelve-station manifest is not yet generated.** The crop job is active at station 012. Station 009's independent audit passes; station 010's audit is still running. The nine remaining stations do not yet have completed crop COCO files and audits.

## Evidence available now

The source dataset's twelve training stations have verified source COCO/image audits. Station 009 has a complete crop audit at `D:\SolarInspectTraining\reports\phase8_crop_geometry_audit_station_009.json`. Station 010 crop generation completed with 39,852 crop images and 251,966 crop annotations; its audit command has not yet returned. The source-to-crop manifest must wait for all twelve zero-issue station audit reports.

## Manifest v2 contract

`backend/training/build_pvis10k_crop_lineage_manifest.py` writes one compact JSONL record per crop image, plus an external summary. Each crop record has:

- station, development split, official final split, and preprocessing version;
- source image ID, relative COCO filename, dimensions and SHA-256;
- crop ID, filename, dimensions and SHA-256;
- crop window `(x, y, width, height)` in source-image coordinates;
- each crop annotation paired directly with its source annotation ID and category;
- a conservative retention status based on whether the source annotation bbox fits inside the crop window;
- source/crop geometry references by COCO SHA-256 and annotation ID.

Original and transformed polygon geometry stays in the immutable source and crop COCO files. The manifest references those records by ID and includes each COCO file's checksum rather than copying large polygon coordinate arrays into every lineage row. It also records the audit and upstream preprocessing-report checksum. The summary includes station source/crop counts, unique emitted and audit-reported omitted source annotations, upstream discard counts, source/crop class counts, source/crop mask-area bins, empty tiles, crop bytes, COCO/audit/report hashes, split-manifest hash, and cross-station filename collision findings. Schema ID: `pvis10k-crop-lineage-record-v2`; summary manifest version: `pvis10k-crop-lineage-v2`.

## Generation command

After the crop container reaches all twelve completion markers and every independent audit passes, run:

```powershell
D:\SolarInspectTraining\venv\Scripts\python.exe backend\training\build_pvis10k_crop_lineage_manifest.py `
  --source-root D:\SolarInspectData\phase7_2026-12-01\official_train `
  --crop-root D:\SolarInspectData\phase8_2026-12-02\official_crops_v1 `
  --image-audit D:\SolarInspectTraining\reports\phase8_image_audit_12_of_12.json `
  --crop-audit-root D:\SolarInspectTraining\reports `
  --split-manifest docs\phase8_split_manifest.md `
  --jsonl D:\SolarInspectTraining\manifests\phase8_train_crop_lineage_v2.jsonl `
  --report D:\SolarInspectTraining\manifests\phase8_train_crop_lineage_v2.summary.json
```

The builder refuses existing final or `.partial` outputs. It checks all twelve per-station audit reports exist with zero issues, their COCO paths/counts match the inputs when recorded, all source and crop IDs resolve, source annotation IDs belong to the correct source image, every crop file is COCO-listed, and station filenames do not collide. Keep the JSONL and summary outside Git. The manifest has not been generated, so no full lineage/hash claim is made.

## Limits and remaining audit work

The station audit JSONs verify crop-level polygon clipping, inverse-coordinate geometry, category and `iscrowd` lineage, rasterized area/bbox, image-tile pixel alignment, duplicate IDs/files, missing/unlisted tiles and source annotation retention. The manifest creates exact annotation-to-source pair references but does not claim that a source instance must occur in every tile. Intentionally omitted source instances must be reconciled against the official upstream report and audit's omitted-source IDs. The all-station report remains PARTIAL until all twelve audits and the final hash manifest are complete.
