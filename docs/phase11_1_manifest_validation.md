# Phase 11.1 manifest validation

The frozen image-level manifest is `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v1.jsonl`. Recomputed SHA-256 is `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`, matching the recorded hash. It has exactly 5,266 JSONL records and covers the twelve official training stations. The recorded source COCO hashes match the frozen summary. Assignments are fit 009/018 (282 images), validation 033 (142), and development-excluded remaining nine training stations (4,842). No held-out test image row is included.

A new hash-enriched manifest was written, leaving v1 untouched. The first v2 used the earlier full image audit; a separate v3 was then generated from the fresh Phase 11.1 audit. Both join the exact frozen source-image identities to image SHA-256 and pHash records. Path/identity set equality, file existence, byte size, station set and 5,266 record count were checked by `enrich_pvis10k_split_manifest.py`.

- v2 JSONL: `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v2.jsonl`
- v2 summary: `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v2.summary.json`
- v2 SHA-256: `f57c6965e0d791571672969c7cd6c62f0d3b231168c09cd0723fa4195e0ce47e`
- v3 JSONL: `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v3.jsonl`
- v3 summary: `D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v3.summary.json`
- v3 SHA-256: `f57c6965e0d791571672969c7cd6c62f0d3b231168c09cd0723fa4195e0ce47e` (identical records and canonical encoding)
- Fresh input image audit: `D:\SolarInspectTraining\reports\phase11_1_exact_manifest_image_audit.json`, SHA-256 `e9c9f390ce10bb6e2a2b6d8636e2748b1cba39b2a1f54827a65977c12bc81fe8`

The v1 record namespace is `(source_station, source_image_id, source_file_name)`; enrichment rejects duplicate keys and mismatched inventories. The fresh audit decoded and hashed 5,266/5,266 training images with zero issues, zero exact duplicate groups and seven near-duplicate candidates. No test-side data was read.
