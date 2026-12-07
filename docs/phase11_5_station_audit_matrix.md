# Phase 11.5 station audit matrix

The states below distinguish completed source checks from crop generation and certification. `CERTIFIED` requires completed generation, a passing independent audit and validated source lineage.

| Station | Source verification | Images / source annotations | Crop state | Certified crop tiles / annotations | Output bytes | Completion marker | Audit command / exit | Hash / geometry / lineage | Final state |
|---|---|---:|---|---|---:|---|---|---|---|
| 009 | SOURCE_VERIFIED | 58 / 16,697 | CROP_GENERATED | 6,264 / 39,891 | 611,598,822 | preserved historical completion | `backend/training/audit_pvis10k_crops.py`; exit 0 fresh recovery audit | Hash PASS; geometry PASS; lineage PASS | CERTIFIED |
| 010 | SOURCE_VERIFIED | 369 / 110,109 | CROP_GENERATED | 39,852 / 251,966 | 3,071,026,016 | preserved historical completion | Historical audit JSON issue_count 0; original exit code unavailable | Hash PASS; geometry PASS; lineage PASS | CERTIFIED |
| 012 | SOURCE_VERIFIED | 979 / 450,500 | CROP_RUNNING | 63,330 observed; annotations pending | 5,709,115,966 image bytes at 2026-12-04 12:20:07 IST | absent | Not run on mutable output | pending | CROP_RUNNING |
| 016 | SOURCE_VERIFIED | 327 / 99,373 | CROP_QUEUED | pending | pending | absent | pending | pending | CROP_QUEUED |
| 017 | SOURCE_VERIFIED | 508 / 80,835 | CROP_QUEUED | pending | pending | absent | pending | pending | CROP_QUEUED |
| 018 | SOURCE_VERIFIED | 224 / 34,709 | CROP_QUEUED | pending | pending | absent | pending | pending | CROP_QUEUED |
| 019 | SOURCE_VERIFIED | 492 / 69,384 | CROP_QUEUED | pending | pending | absent | pending | pending | CROP_QUEUED |
| 020 | SOURCE_VERIFIED | 527 / 96,650 | CROP_QUEUED | pending | pending | absent | pending | pending | CROP_QUEUED |
| 021 | SOURCE_VERIFIED | 889 / 82,394 | CROP_QUEUED | pending | pending | absent | pending | pending | CROP_QUEUED |
| 029 | SOURCE_VERIFIED | 289 / 41,691 | CROP_QUEUED | pending | pending | absent | pending | pending | CROP_QUEUED |
| 033 | SOURCE_VERIFIED | 142 / 18,675 | CROP_QUEUED | pending | pending | absent | pending | pending | CROP_QUEUED |
| 034 | SOURCE_VERIFIED | 462 / 477,524 | CROP_QUEUED | pending | pending | absent | pending | pending | CROP_QUEUED |

009/010 detailed evidence and the 46,120-file recovery comparison are preserved in the Phase 11.3/11.4 reports and external manifest `D:\SolarInspectTraining\manifests\phase11_3_recovery_file_manifest.jsonl` (manifest SHA-256 `267ab74c03cc5263e726e93b8ca2170f1d5887edc42aab13f89518fe69862f46`; summary SHA-256 `fe1a5cc4aa42bfb7b6fe5e6965af6924a66d872d5875c496b448cc88a682caae`). It records 46,120 file-level hashes and zero mismatches. The historical station 010 audit summary has zero issues but its original process exit code was not retained; do not invent one. No partial station 012 audit was run. After each station's marker, record the exact audit command, exit code and output JSON before setting `AUDIT_PASSED` or `CERTIFIED`.
