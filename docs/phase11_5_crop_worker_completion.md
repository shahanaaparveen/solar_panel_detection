# Phase 11.5 crop worker completion

**Status: IN PROGRESS.** The crop worker was reidentified at 2026-12-04 12:19:44 IST and is the same process preserved in Phases 11.3–11.4.

| Evidence | Observation |
|---|---|
| Container | `solar-inspect-phase11-crop-recovery-v2`, ID `ffcd5f771952fe2ec2fbb44f23b8c32588e332b2f0dd9cca902b926934b29b33` |
| State / start | running; `2026-12-03T17:07:05.1497148Z` |
| Process | PID 48491 `python preprocess/crop.py --input-dir /data/pvis10k/train/012 --output-dir /outputs/train-crop/012 --extension .jpg` |
| Parent / queue | PID 48458 bash `/run_phase11_crop_recovery.sh`; source mount read-only |
| Current station / progress | 012; latest captured counter 63,018 / 105,732 (59.6%) |
| Output | `D:\SolarInspectData\phase11_2026-12-03\official_crops_v2\train-crop\012` |
| Log | `D:\SolarInspectTraining\reports\phase11_crop_recovery.log` |
| Inventory snapshot | 63,330 image files, 5,709,115,966 bytes at 12:20:07 IST, after the log read while files were still being created |
| Free space | 75,318,190,080 bytes on D: at inventory snapshot |
| Completion | No `STATION_DONE=012` or `STATION_START=016`; station 012 has no completed COCO JSON yet |

The worker queue is 012, 016, 017, 018, 019, 020, 021, 029, 033, 034. Each station runs the official cropper and then `crop_coco.py`; the driver writes `STATION_DONE` only after both succeed. Do not classify a station as generated or start its audit before that marker and process transition.

At this snapshot, 459,282 possible windows remain across the twelve stations (568,728 theoretical windows less 46,116 certified 009/010 crops and 63,330 observed 012 outputs). At the conservative historical rate of 89.3 KB per tile, that is about 41.0 GB of image output. Add the previous planning allowances (8 GB COCO/report, 5 GB lineage, 2 GB temporary, 1 GB training, 15 GB reserve): about 72.0 GB required vs 75.3 GB free, roughly 3.3 GB headroom. This is an estimate, not a guarantee. Recheck storage before adding scans or copying artifacts. Initial D: free space at crop-worker creation was not recorded.

No worker restart, stop, competing crop process, deletion, or modification of test data was performed. Station 012's initial 131-file discrepancy evidence is preserved separately at `D:\SolarInspectTraining\reports\phase11_4_station012_count_reconciliation.json` and is not a substitute for its final audit.

The 12:19:44–12:20:07 live read showed log counter 63,018 followed by inventory 63,330. A later read reached log counter 63,664 and found all 312 intervening counters 63,019–63,330 in the log with their named files present. As with the earlier 131-file case, this confirms asynchronous log/inventory capture lag, not a set of unexplained missing outputs. It does not replace the final synchronized inventory or geometry audit after station completion.
