# Phase 11.1 split leakage report

The frozen development split is source-station disjoint: fit 009 and 018 (282 original images), validation 033 (142), and nine other official training stations excluded from development selection (4,842). The original manifest SHA-256 matches its frozen value. The v2 hash-enriched manifest records 5,266 image SHA-256 values and no held-out test records.

The fresh exact-image scan reported zero duplicate groups; the pHash candidate scan reported seven pairs, all within individual stations. dHash, ORB local feature matching with RANSAC, and visual inspection classified each as a related but distinct capture. No candidate crosses fit/validation station assignments. Near-duplicate search has inherent false negatives, and this candidate review does not prove absence of all visual overlap or repeated capture sequences.

Every crop and future augmentation must inherit its source image's station assignment. Complete crop lineage for the final twelve stations is pending because only 009 and 010 have completed audits in the recovery root. Station 033 was used in the earlier YOLO threshold exploration; disclose that validation-set reuse when interpreting future development metrics. The nine held-out official test stations remain sealed and were not used in this audit.
