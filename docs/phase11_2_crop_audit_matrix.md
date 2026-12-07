# Phase 11.2 crop audit matrix

Snapshot 2026-12-04 10:37 IST. Crop output root: `D:\SolarInspectData\phase11_2026-12-03\official_crops_v2\train-crop`. Source root is the previously verified official training release. “Audit PASS” is based on independent crop audit reports plus recovery copy SHA-256 equality, not on directory existence.

| Station | Source images / annotations | Tiles / crop annotations | Current output | Independent audit | Retained / filtered source annotations |
|---|---:|---:|---|---|---|
| 009 | 58 / 16,697 | 6,264 / 39,891 | Complete, copied and hash verified | PASS, zero issues | 16,697 / 0 |
| 010 | 369 / 110,109 | 39,852 / 251,966 | Complete, copied and hash verified | PASS, zero issues | 110,107 / 2 official minimum-size filters |
| 012 | 979 / 450,500 | 28,957 so far / pending | ACTIVE, incomplete | NOT RUN on partial tree | Pending |
| 016 | 327 / 99,373 | pending | QUEUED | NOT RUN | Pending |
| 017 | 508 / 80,835 | pending | QUEUED | NOT RUN | Pending |
| 018 | 224 / 34,709 | pending | QUEUED | NOT RUN | Pending |
| 019 | 492 / 69,384 | pending | QUEUED | NOT RUN | Pending |
| 020 | 527 / 96,650 | pending | QUEUED | NOT RUN | Pending |
| 021 | 889 / 82,394 | pending | QUEUED | NOT RUN | Pending |
| 029 | 289 / 41,691 | pending | QUEUED | NOT RUN | Pending |
| 033 | 142 / 18,675 | pending | QUEUED | NOT RUN | Pending |
| 034 | 462 / 477,524 | pending | QUEUED | NOT RUN | Pending |

The station 010 omitted annotation IDs 69930 and 85054 were checked against the official COCO cropper's minimum-bbox-size disposition. No other source annotation was unaccounted for. The complete queue is controlled by the existing script at `D:\SolarInspectTraining\run_phase11_crop_recovery.sh`; it processes each station's image crops before writing its COCO crop JSON. No audits were launched on partial station 012 or queued stations.
