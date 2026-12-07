# Phase 11.2 station completion report

**Status: INCOMPLETE — recovery worker is actively generating station 012.** Snapshot 2026-12-04 10:37 IST. The existing worker was inspected and left running; no competing crop process was started.

| Worker fact | Observed value |
|---|---|
| Container | `solar-inspect-phase11-crop-recovery-v2` |
| Container ID | `ffcd5f771952fe2ec2fbb44f23b8c32588e332b2f0dd9cca902b926934b29b33` |
| State | running |
| Active command | `python preprocess/crop.py --input-dir /data/pvis10k/train/012 --output-dir /outputs/train-crop/012 --extension .jpg` |
| Output root | `D:\SolarInspectData\phase11_2026-12-03\official_crops_v2\train-crop` |
| Current station progress | 28,957 / 105,732 tiles (27.4%) |
| Available D: space | about 78.6 GB |
| Container start time | 2026-12-03 17:07 UTC |

The read-only recovery script runs `crop.py` then `crop_coco.py` for stations 012, 016, 017, 018, 019, 020, 021, 029, 033 and 034 in sequence. Only directories 009, 010, and partial 012 currently exist in the recovery output. No `instances.json` or completion marker is present for 012 yet. Its output is therefore not complete, and must not be audited or marked complete as though finished.

Stations 009 and 010 were previously independently audited and then copied into the recovery root. Their 46,120 files were independently SHA-256 compared to the audited source trees, with zero mismatches. Station 009: 6,264 tiles and 39,891 crop annotations. Station 010: 39,852 tiles and 251,966 crop annotations; two documented official minimum-size filters. Audit and copy evidence is described in Phase 11.1 reports.

Station completion remains pending for 012 and the nine queued stations. At current observed throughput this is a long-running job; let the existing process continue and recheck its status, exit result and completion markers before auditing each station. Do not regenerate 009/010.
