# Phase 11.3 split freeze report

The original 5,266-image source manifest SHA-256 was recomputed and still matches `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`. It remains unchanged. Hash-enriched manifest v3 is `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v3.jsonl`, SHA-256 `f57c6965e0d791571672969c7cd6c62f0d3b231168c09cd0723fa4195e0ce47e`.

Frozen development assignment is station-disjoint: development fit 009/018 (282 original images); development validation 033 (142); development-excluded 010/012/016/017/019/020/021/029/034 (4,842). Every derivative must inherit its source station's assignment. Final fixed-epoch official training may use all twelve train stations after development choices are frozen. Station 033 was used in earlier YOLO threshold exploration; report that reuse when interpreting future validation results.

The fresh source scan reported zero exact duplicate groups. Seven pHash candidates were reviewed using dHash, ORB/RANSAC and side-by-side sheets; all seven are “related but distinct” captures within single stations, with zero fit/validation cross-split pairs. Keep candidate review JSON and image hashes intact. Full crop/derivative leakage certification is PARTIAL until all twelve station lineage records exist. No test station or test image was read.
