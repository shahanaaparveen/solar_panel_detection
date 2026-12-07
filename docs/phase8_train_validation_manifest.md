# Phase 8 train/validation manifest

**Manifest:** `pvis10k-v1-station-holdout-v1` (provisional development validation; final official training is separate).

| Purpose | Stations | Rules |
|---|---|---|
| Development fit | 009, 018 | Fit preliminary experiments only on crops inherited from these station trees. |
| Development validation | 033 | Use for schedule/model selection; disclose prior exploratory YOLO box-threshold use. |
| Development excluded | 010, 012, 016, 017, 019, 020, 021, 029, 034 | Neither fit nor validation for this provisional fold. |
| Official final training | 009, 010, 012, 016, 017, 018, 019, 020, 021, 029, 033, 034 | After the schedule is frozen, start a fresh official ten-epoch run from original ResNet-50 initialization on all twelve. |
| Sealed final test | 004, 005, 006, 013, 022, 028, 030, 031, 032 | No access for this phase; use only after model/settings are frozen. |

No random tile split is allowed. Every crop inherits `(station_id, source_image_id)` from the source station COCO. A reviewed near-duplicate audit found seven adjacent-frame candidate pairs, each pair within one station; none bridges development fit and validation. The underlying split is also recorded in [phase8_split_manifest.md](D:/Solar_Panel_Detection/docs/phase8_split_manifest.md).

After all 12 crop stations are independently audited, `backend/training/build_pvis10k_crop_lineage_manifest.py` emits one JSONL record per crop with source image SHA-256, crop SHA-256, source and crop IDs, image dimensions, crop window, all crop annotation IDs, source annotation IDs, station and both development/final split assignments. It produces an external summary containing per-station counts, source/crop COCO hashes, manifest hash, and cross-station filename collision evidence. The manifest command and paths are documented in [phase8_training_lineage_report.md](D:/Solar_Panel_Detection/docs/phase8_training_lineage_report.md).

**Current state:** split assignment is defined; the full crop hash manifest is not yet generated because the official crop job is active (station 012 as of the 2026-12-02T17:54:25Z snapshot), station 010's independent geometry audit is still running, and only stations 009 and 010 have completed crop generation. Do not treat this document as evidence that all crop records were already hashed.
