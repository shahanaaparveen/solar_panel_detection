# Phase 11.2 master lineage report

**Status: PARTIAL; no twelve-station master lineage manifest is published.** The existing lineage builder intentionally checks for clean independent audits for all twelve stations before emitting its JSONL. Only 009 and 010 satisfy that gate, so invoking it against the final recovery root would either fail early or risk an incomplete artifact. The certified master manifest must wait for all stations.

Validated source lineage evidence:

- Source image manifest v1: 5,266 records, SHA-256 `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`.
- Fresh image audit: 5,266 decoded images, zero issues, image SHA-256 and pHash per record; no held-out test images read.
- Hash-enriched source manifest v3: `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v3.jsonl`, SHA-256 `f57c6965e0d791571672969c7cd6c62f0d3b231168c09cd0723fa4195e0ce47e`.
- Stations 009/010 crop audits link every retained crop annotation to its source annotation and image, check polygon clipping and rasterized geometry, and report no structural issues. Source/output file hashes match in the recovery copy manifest.

The current builder is `backend/training/build_pvis10k_crop_lineage_manifest.py`. It emits crop-level records with source station/image IDs, source image hashes, crop coordinates and hashes, annotation lineage references, class IDs, retention status, category counts, mask-size bins, station split assignment, input COCO hashes, audit hashes and a JSONL checksum. It rejects missing/non-passing station audits, inconsistent COCO references and overwrite attempts. Full use is blocked until stations 012 and 016–034 complete and pass independent audit.

Required next certification: capture the final worker exit status and per-station completion evidence; independently audit each recovery station; check all source annotation dispositions against official crop reports; then run the builder once into a fresh external release path. Retain stable geometry references (source/crop COCO SHA-256 plus annotation IDs) and include transformed geometry fields or a separately hashed geometry table. Do not call a partial manifest complete.
