# Phase 11.1 station audit matrix

Snapshot: 2026-12-04 09:40 IST. “Source verified” means the official training archive/source was verified in earlier dataset phases; this report does not reread sealed test stations.

| Station | Source verified | Crop output in recovery root | Independent crop audit | Lineage |
|---|---|---|---|---|
| 009 | PASS | PASS, 6,264 tiles; copy SHA-256 verified | PASS, zero issues | Per-station audit and source annotations accounted |
| 010 | PASS | PASS, 39,852 tiles; copy SHA-256 verified | PASS, zero issues; two expected minimum-size filters | Per-station audit and source annotations accounted |
| 012 | PASS | PARTIAL, worker active (20,118 / 105,732 at snapshot) | NOT RUN; output incomplete | NOT COMPLETE |
| 016 | PASS | QUEUED | NOT RUN | NOT COMPLETE |
| 017 | PASS | QUEUED | NOT RUN | NOT COMPLETE |
| 018 | PASS | QUEUED | NOT RUN | NOT COMPLETE |
| 019 | PASS | QUEUED | NOT RUN | NOT COMPLETE |
| 020 | PASS | QUEUED | NOT RUN | NOT COMPLETE |
| 021 | PASS | QUEUED | NOT RUN | NOT COMPLETE |
| 029 | PASS | QUEUED | NOT RUN | NOT COMPLETE |
| 033 | PASS | QUEUED | NOT RUN | NOT COMPLETE |
| 034 | PASS | QUEUED | NOT RUN | NOT COMPLETE |

Recovery root: `D:\SolarInspectData\phase11_2026-12-03\official_crops_v2\train-crop`. The active sequential worker processes 012 first and then the remaining stations. No completion marker or independent audit is assumed for queued stations.
