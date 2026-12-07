# Phase 11.4 master lineage report

**Status: BLOCKED until all twelve station audits pass.** The master crop lineage manifest has not been generated. The existing builder requires complete station outputs and passing audits; station 012 is still being written and nine stations remain queued.

The frozen source manifest remains unchanged and its SHA-256 was recomputed in this phase:

`D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v1.jsonl`  
SHA-256: `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87` (matches the expected digest).

The hash-enriched v3 manifest remains `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v3.jsonl`, SHA-256 `f57c6965e0d791571672969c7cd6c62f0d3b231168c09cd0723fa4195e0ce47e`. The source-level split is station-disjoint: fit 009/018 (282 source images), validation 033 (142), and 4,842 development images excluded from this initial fit/validation. The held-out test stations were not accessed. Station 033 has prior YOLO threshold-exploration exposure, which must remain disclosed.

When the queue completes, build a single external JSONL/SQLite manifest containing source station/image IDs and hashes, original annotation IDs and polygons, each crop ID/path/hash and origin coordinates, transformed polygon/bbox/dimensions, and retained/filter reason. Verify every crop reference and split inheritance against the frozen source manifest. Preserve official minimum-size filtering separately from unexpected omissions. Crop annotation rows are overlap-replicated objects, not unique panel identities.
