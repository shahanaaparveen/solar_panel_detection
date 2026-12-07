# Phase 8 crop and split lineage

**Status: PARTIAL; source-image lineage is verified, full crop manifest builder is prepared but waits for all twelve passing crop audits.** The official crop JSON structure includes crop `id`, `file_name`, dimensions, `source_image_id`, `source_file_name`, `x_offset`, `y_offset`; crop annotations include crop annotation `id`, `image_id`, `category_id`, transformed segmentation/bbox/area, `source_image_id`, and `source_annotation_id`. Station identity is provided by the station-specific directory. The independent crop auditor verifies these links and transforms against unchanged source COCO data.

## Split policy

Development split version `pvis10k-v1-station-holdout-v1` is station-disjoint:

- Development fit: stations 009 and 018.
- Development validation: station 033.
- Development excluded from that preliminary experiment: 010, 012, 016, 017, 019, 020, 021, 029, 034.
- Official final fit after schedule selection: all twelve official training stations.
- Official final test: 004, 005, 006, 013, 022, 028, 030, 031, 032, sealed and untouched.

The split is not a random crop split. Source images and all derived crops inherit their station's assignment. Seven reviewed near-duplicate pHash candidates are within one station each; no reviewed pair crosses the 009/018 fit and 033 validation partition. The validation station's prior box-detector threshold exploration is disclosed in `phase8_split_manifest.md`.

## Reproducible file manifest

`backend/training/build_pvis10k_crop_lineage_manifest.py` emits manifest schema v2: one JSONL record per crop, with station and split assignments, image IDs/names/dimensions/hashes, crop window, and explicit per-crop annotation-to-source-annotation pairs. Polygon geometries remain in source/crop COCO files and are referenced by their SHA-256 plus annotation ID to avoid duplicating huge coordinate arrays. It records preprocessing version, retention/bbox-window status and audit references. The builder hashes every crop image and COCO/report/audit file, checks source/crop identity, exact audit paths/counts, all twelve zero-issue audits, per-station file-vs-COCO inventory and cross-station filename collisions. It refuses to overwrite an existing final or partial output.

After all station crops exist and per-station audits pass, generate the external manifest:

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

The JSONL is the file-level lineage manifest; the summary records its SHA-256, station counts, unique emitted source annotations, audit/upstream report/COCO hashes, split-manifest hash and any cross-station filename collisions. These files remain outside Git. The command has not been run because only stations 009 and 010 have completed crop generation, the independent audit for 010 is running, and stations 012–034 are incomplete.

## Duplication semantics

One panel may be clipped into more than one overlapping training crop, per the official stride/overlap rule. The source annotation ID is retained on each generated crop annotation, and each transformed polygon is stored in the station crop COCO. Preserve these per-crop samples for official training; do not count them as separate full-image ground-truth panels. Full-image prediction evaluation uses the upstream tile-stitching and duplicate-suppression rules. Any custom evaluation must map outputs to source coordinates and reconcile overlap explicitly.
