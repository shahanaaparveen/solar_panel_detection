# Phase 11.2 duplicate and leakage certificate

**Source-level certificate: PASS for the frozen 5,266-image manifest. Crop-level certificate: PARTIAL pending all-station lineage.**

- Frozen source manifest SHA-256 matches `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`.
- Fresh image scan: 5,266 images, zero decode/metadata issues, zero exact SHA-256 duplicate groups.
- Seven pHash candidates were compared with dHash, ORB/RANSAC and human visual review. All seven are “related but distinct” neighboring frames, all within a single station; there are zero candidate pairs crossing fit/validation.
- Development split is station-disjoint: fit 009/018 (282 images), validation 033 (142 images), development-excluded 010/012/016/017/019/020/021/029/034 (4,842 images). Final official training can use all twelve stations after development selection is frozen.
- No test images or test stations were read for this workstream.
- Station 033 had been used in earlier YOLO threshold exploration; future validation results must disclose this reuse.

Review artifacts: `D:\SolarInspectTraining\reports\phase11_1_exact_manifest_image_audit.json` and `D:\SolarInspectTraining\reports\phase11_1_near_duplicate_candidates_fresh.json`. The candidate JSON records source SHA-256, station, dimensions, pHash/dHash distances, ORB matches and inliers, and per-pair review rationale.

For crops, leakage certification remains partial because station 012 and nine queued stations have no completed independent audit/lineage manifest. Once complete, verify each source image and all crop/augmentation descendants retain one station assignment, and rerun exact/near duplicate checks across derivative records before freezing the release.
