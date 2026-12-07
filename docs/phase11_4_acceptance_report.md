# Phase 11.4 acceptance report

Snapshot: 2026-12-04 12:02:39 IST. The original crop worker remains active. This is an interim acceptance assessment; the twelve-station release objective is not yet met.

| Gate | Status | Evidence / blocker |
|---|---|---|
| A. Existing worker preserved | PASS | Original container/process ID confirmed running; no restart, stop or competing worker issued |
| B. Reported 131-count gap reconciled | PASS | Exact 131 subsequent log records; all unique output files exist, decode as 512×512 JPEGs, and have unique SHA-256 values; JSON evidence external to Git |
| C. Crop generation complete for 12 stations | BLOCKED | 012 active at 53.7% log progress; nine stations queued |
| D. All twelve independent audits passed | BLOCKED | Only 009/010 pass; 012 mutable; nine not generated |
| E. 009/010 remain verified | PASS | Existing independent audits and fresh 009 recovery audit retained |
| F. All recovery file hashes match | PASS | Existing full 46,120-file SHA-256 verification has zero mismatches; no changes to those trees in this phase |
| G. Complete master lineage manifest | BLOCKED | Builder requires all twelve completed/audited stations |
| H. Complete lineage checks | BLOCKED | Master manifest not built |
| I. Frozen source manifest hash | PASS | Recomputed SHA-256 matches expected `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87` |
| J. Train/validation separation | PARTIAL | Source split station-disjoint and reviewed near-duplicate candidates clean; crop inheritance checks await master lineage |
| K. Visual audit all stations | PARTIAL | Six samples inspected for 009/010 only |
| L. Final dataset statistics | BLOCKED | Certified totals only for 009/010; remaining stations incomplete |
| M. Official Mask R-CNN configuration | PARTIAL | Static/helper checks pass; actual MMDetection runtime and full dataset loader not validated |
| N. GPU handoff | PARTIAL | Linux/CUDA scaffold documented; compatible GPU environment not validated |
| O. Genuine model training | BLOCKED | No CUDA GPU; no trained checkpoint |
| P. Checkpoint verification | BLOCKED | No Solar Inspect checkpoint exists |
| Q. Genuine validation predictions | BLOCKED | No trained checkpoint |

Commands/evidence used in this phase: `docker inspect -f '{{.Id}} {{.State.Status}} {{.State.StartedAt}}' solar-inspect-phase11-crop-recovery-v2`; `docker top solar-inspect-phase11-crop-recovery-v2 -eo pid,ppid,comm,args`; read-only `docker exec ... sed` inspection of `preprocess/crop.py`; read-only counter/file reconciliation using `D:\SolarInspectTraining\reports\phase11_crop_recovery.log`; JPEG decode verification for the 131 affected outputs with `backend\.venv\Scripts\python.exe`; `Get-FileHash ...phase11_pvis10k_dev_split_v1.jsonl -Algorithm SHA256`; and `Get-PSDrive D`. No held-out test data was accessed. No crop audit was run on station 012 while mutable. No application code or verified station 009/010 crops were changed.
