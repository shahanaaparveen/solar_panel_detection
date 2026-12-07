# Phase 11.4 crop process report

**Status: crop generation remains active.** Snapshot 2026-12-04 12:02:39 IST. The original worker was identified and left running; no new crop job was started.

| Field | Observed value |
|---|---|
| Container | `solar-inspect-phase11-crop-recovery-v2` |
| Container ID | `ffcd5f771952fe2ec2fbb44f23b8c32588e332b2f0dd9cca902b926934b29b33` |
| State / start | running / `2026-12-03T17:07:05.1497148Z` |
| Processes | `bash /run_phase11_crop_recovery.sh`; PID 48491 `python preprocess/crop.py --input-dir /data/pvis10k/train/012 --output-dir /outputs/train-crop/012 --extension .jpg` |
| Station / counter | 012 / 56,766 of 105,732 (53.7%) in host recovery log at the sampling window start |
| Output inventory | 56,852 `.jpg` files in `.../train-crop/012/images`; enumeration ended 1.52 seconds after the log read began |
| Output bytes | 5,162,134,212 image bytes at the inventory snapshot |
| Available D: space | 75,882,377,216 bytes at the inventory snapshot |
| Output root | `D:\SolarInspectData\phase11_2026-12-03\official_crops_v2\train-crop` |
| Output directory created | `2026-12-03T17:07:06Z`; official `crop.py` refuses to run when the output directory already exists, so no prior output tree was overwritten |
| Source mount | `/data/pvis10k/train` is read-only |
| Host recovery log | `D:\SolarInspectTraining\reports\phase11_crop_recovery.log` |
| Completion marker / partial artifacts | No `STATION_DONE=012` or `STATION_START=016` marker; only `images` exists for 012, no COCO JSON or known temp files yet |
| Errors / warnings | No error, warning, traceback or failed-operation tokens in the captured host log at the inspection snapshot |

The crop code increments and prints its progress counter before writing each corresponding JPEG. Its progress uses carriage returns, and the host log is streamed separately from directory enumeration. Therefore a log read and a live directory count are not an atomic snapshot. In the earlier 11:57:19.314–11:57:20.962 IST comparison, the captured log counter stayed at 54,826 while the inventory reached 54,917; later the log contained all 91 counters 54,827–54,917 and every referenced image existed. The 12:02:38.082–12:02:39.601 sample similarly spanned 86 files while the captured counter began at 56,766; a later log read reached 57,844 and contained all 86 counters 56,767–56,852, with all referenced files present. This confirms capture/transport lag, not missing files. The original 131-count case is separately reconciled in the count report and JSON evidence.

Capacity remains tight enough to monitor. Using the prior conservative station-012 mean of 89.3 KB per tile and 465,760 expected windows remaining (568,728 total windows less 46,116 certified 009/010 tiles and 56,852 observed 012 tiles), remaining image output is roughly 41.6 GB. Adding the prior planning allowances—about 8 GB COCO/report, 5 GB lineage, 2 GB temporary, 1 GB training output and 15 GB reserve—gives roughly 72.6 GB versus 75.9 GB free, about 3.3 GB planning headroom. This estimate is uncertain and must be recalculated as stations complete. No pause point or interruption is authorized or needed at the current snapshot.

Queue order remains 012, 016, 017, 018, 019, 020, 021, 029, 033, 034; each runs official `crop.py`, then `crop_coco.py`, and emits `STATION_DONE` only after both succeed. Do not audit a station until its worker transition/marker confirms that it is no longer being written.
