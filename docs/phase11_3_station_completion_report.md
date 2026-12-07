# Phase 11.3 station completion report

**Status: INCOMPLETE; do not restart the active process.** Snapshot 2026-12-04, approximately 11:2x IST. The existing recovery worker is running station 012; the nine later stations are queued in that same shell script.

| Item | Live observation |
|---|---|
| Container | `solar-inspect-phase11-crop-recovery-v2` |
| Container ID | `ffcd5f771952fe2ec2fbb44f23b8c32588e332b2f0dd9cca902b926934b29b33` |
| State | running |
| Container process | PID 48491, `python preprocess/crop.py --input-dir /data/pvis10k/train/012 --output-dir /outputs/train-crop/012 --extension .jpg` |
| Container start | 2026-12-03 17:07:05 UTC |
| Recovery output | `D:\SolarInspectData\phase11_2026-12-03\official_crops_v2\train-crop` |
| Latest log | Container log, inspected live; progress counter 40,597 / 105,732 for station 012 (38.4%) |
| Output inventory | 40,728 image files currently present in station 012 at the filesystem count snapshot |
| Station 012 output bytes | 3,709,882,696 bytes at the same filesystem snapshot |
| Free D: space | 77,399,207,936 bytes (about 77.4 GB decimal) |

The queue script is `D:\SolarInspectTraining\run_phase11_crop_recovery.sh`. It sequentially runs official `crop.py` and then `crop_coco.py` for 012, 016, 017, 018, 019, 020, 021, 029, 033 and 034. The output directory currently contains 009 and 010, plus partial 012. Station 012 has no completed crop COCO report/marker yet. The source data mount is read-only; the worker's output is not.

`crop.py` explicitly refuses an existing output directory. The current pipeline has no safe in-place resume mode; interruption would leave station 012 partial and an ordinary rerun would refuse that directory. Since the worker remains live and advancing, it was preserved. No second crop process was started.

## Storage runway

The 5,266 source images are all 5,280×3,956; the pinned 512-pixel/448-stride recipe yields 108 windows per source image (568,728 total). Based on the current inventory of 40,728 station-012 tiles, 481,884 expected tiles remain across 012's remainder and the queued stations. Completed 009/010 crop directories consume 611,598,822 and 3,071,026,016 bytes. Their JPEGs average 76.6 KB/tile; the first 30,559 station-012 tiles occupied 2,729,170,321 bytes (~89.3 KB/tile).

Capacity planning uses the higher station-012 rate for remaining JPEGs (~43.0 GB), five times the measured 009/010 COCO/report overhead (~8 GB), a 5 GB lineage allowance, 2 GB peak temporary allowance, 1 GB future training outputs, and a 15 GB free-space reserve: ~74.0 GB total against ~77.4 GB free, leaving ~3.4 GB of planning headroom. These are estimates, not a guaranteed upper bound; JPEG and annotation sizes vary by station. Recheck free space frequently and recalculate after station completion. The current worker writes final tiles directly and `crop_coco.py` writes each station's COCO output only after image cropping finishes. Do not pause or restart at present. If free space approaches the 15 GB reserve, immediately reassess rather than allowing the drive to fill.
