# Phase 11.5 acceptance report

Snapshot 2026-12-04 12:20:07 IST. This is an interim release assessment. The crop worker is active; full dataset certification and model release are not complete.

| Gate | Status | Evidence / blocker |
|---|---|---|
| A. Existing crop worker completed safely | PARTIAL | Original worker identified, running and preserved; it has not completed its queue |
| B. Station 012 completed | BLOCKED | 63,018/105,732 log progress (59.6%); 63,330 images inventoried; no COCO output or completion marker |
| C. Remaining stations completed | BLOCKED | Nine stations are queued in original process |
| D. All twelve station audits passed | BLOCKED | Only 009/010 certified; active and queued station audits pending |
| E. 009/010 remain verified | PASS | Existing independent audits and complete recovery hash report retained |
| F. Master lineage manifest complete | BLOCKED | Requires all stations complete and audited |
| G. Source references validated | PARTIAL | Source-level manifests/audits exist; complete crop-lineage validation pending |
| H. Crop references validated | PARTIAL | Certified 009/010 only; rest pending |
| I. Frozen source manifest verified | PASS | Recomputed SHA-256 matches expected v1 hash |
| J. No unresolved split leakage | PARTIAL | Station-disjoint source split and reviewed seven near-duplicate candidates; crop inheritance/release checks pending |
| K. Full statistics generated | BLOCKED | Certified values cover 009/010 only |
| L. Stratified visual audit completed | PARTIAL | Six reviewed examples cover 009/010; ten stations pending |
| M. Certified training release created | BLOCKED | Twelve-station gates incomplete; no release manifest or release hash |
| N. Official Mask R-CNN config validated | PARTIAL | Source/revision/hash and static architecture/schedule checked; runtime/dataloader not validated |
| O. GPU training environment verified or blocked | PARTIAL | Explicitly blocked: CPU-only host, no CUDA, no MMDetection stack |
| P. Genuine training run completed | BLOCKED | No GPU and no certified dataset |
| Q. Checkpoint checksum verified | BLOCKED | No Solar Inspect trained checkpoint exists |
| R. Genuine validation predictions produced | BLOCKED | No trained checkpoint |
| S. Mapping accepts actual model predictions | BLOCKED | No genuine model prediction artifact exists |

Reinspection commands included `docker inspect -f '{{.Id}} {{.State.Status}} {{.State.StartedAt}}' solar-inspect-phase11-crop-recovery-v2`, `docker top ...`, live host-log and station-output inventory, `Get-PSDrive D`, `Get-FileHash D:\SolarInspectTraining\manifests\phase11_pvis10k_dev_split_v1.jsonl -Algorithm SHA256`, local upstream `git -C D:\SolarInspectTraining\repos\PVDataset rev-parse HEAD` and config `Get-FileHash`, `D:\SolarInspectTraining\venv\Scripts\python.exe` CUDA/framework checks, and `nvidia-smi` availability. The earlier Phase 11.4 131-file evidence was preserved. No held-out station was accessed. No commits, pushes, resets, cleanups, crop restarts or new competing processes were performed.
