# Phase 11 Training Split Manifest

**Manifest status: FROZEN for the documented development protocol; full crop lineage and fresh leakage-scan gates remain pending.**

## Development split for schedule and threshold selection

Use the existing documented split `pvis10k-v1-station-holdout-v1`:

- Fit: stations `009`, `018`.
- Development validation: station `033`.
- Excluded from that preliminary split: `010`, `012`, `016`, `017`, `019`, `020`, `021`, `029`, `034`.
- Final fixed-schedule benchmark fit, after schedule selection: all 12 official training stations `009, 010, 012, 016, 017, 018, 019, 020, 021, 029, 033, 034`.
- Official held-out test stations: `004, 005, 006, 013, 022, 028, 030, 031, 032`; remain sealed until checkpoint and inference settings freeze.

All crops inherit the source image/station assignment. Do not random-split tiles or put overlapping crops from one original image in different splits. Augmented derivatives, if later introduced, inherit their source assignment. The prior split report disclosed that station 033 was used during YOLO box-detector threshold exploration; it is suitable for development checks but not an untouched independent test.

The source near-duplicate review previously reported seven candidates confined within individual stations and no reviewed crossing between the 009/018 fit stations and 033 validation. Re-run cross-split duplicate analysis against the exact frozen image manifest before any claim of leakage-free validation. This phase has not completed that new run. The nine test stations are not inputs to split construction or training.

An image-level JSONL was generated outside Git from all twelve training `instances.json` files by `backend/training/build_pvis10k_split_manifest.py`. It records all 5,266 official training images, station assignment, source image ID/name/dimensions, per-image annotation count, station COCO SHA-256, and final-fit membership. The JSONL SHA-256 is `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`. Its companion summary is `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v1.summary.json`; the JSONL is `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v1.jsonl`. Assignment totals: development fit 282 images / 51,406 annotations; validation 142 / 18,675; development excluded 4,842 / 1,508,460. The final official run includes all 5,266 images from all twelve train stations. Held-out test station files were not enumerated by the builder.

## Freeze requirements

Before training, emit a machine-readable manifest with dataset release, PVDataset revision, station, source image ID/hash, crop ID/hash, source annotation IDs, and split. Hash that manifest and the station audit summary. Keep JSONL/summary outside Git. Mark this split frozen only after all source and crop audits pass and near-duplicate review is rerun; until then it is a reproducible policy, not a complete artifact.
