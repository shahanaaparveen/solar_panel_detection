# Phase 10 Crop Process Status

## Observed state

At inspection time there was no crop container in `docker ps -a` and no active crop/downloader process in the Windows process inventory. The prior container ID `dd92be1d2edaf51616d979ec3e67a1946e7171cdd9184dfdb0a69bd4386dd1f5` was absent. The Docker preprocessing image `solar-inspect-pvis-preprocess:phase8` remains available.

The last `phase8_full_crop_run.log` line reports `[17238/105732]` (16.3% of the recorded crop workload), timestamped before the current inspection. The log filename sequence suggests this is station 012, but it is not a live process record and station attribution is not asserted from this line alone. The log and `phase8_crop_monitoring_snapshot.json` are historical evidence only, not a live progress indicator. The `official_crops_v1/train-crop` output contains station 009 (6,264 image tiles; prior geometry audit PASS), station 010 (39,852 image tiles; final output present, audit pending), and station 012 (12,122 image tiles; incomplete, without final `instances.json`/completion report). Stations 016, 017, 018, 019, 020, 021, 029, 033, and 034 have no completed outputs in this tree.

The official crop script exits if an output directory already exists; it is not safe to rerun over the partial station 012 output. Existing data was left untouched. Although approximately 85 GB were free on D: during inspection, free space alone is insufficient to establish safe resumability or expected final footprint. No new crop process was started because a verified resumable invocation and complete space estimate were not established.

## Next safe action

Implement/verify a fresh-output resume workflow that reuses audited completed station outputs read-only, writes station 012 and later stations to a new output root, records source hashes/manifests, and checks free space before launch. Audit station 010 and the final consolidated dataset before training. Do not use the stale monitor snapshot as a restart cursor.
