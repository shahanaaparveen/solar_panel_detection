# Phase 12 dataset certification

**Status: BLOCKED — the twelve-station dataset is not certified or released.** Snapshot 2026-12-04 12:35 IST. The original crop process remains active on station 012; the driver has emitted only `STATION_START=012`. It has not emitted `STATION_DONE=012` or started station 016.

## Live process and storage

- Container `solar-inspect-phase11-crop-recovery-v2`, ID `ffcd5f771952fe2ec2fbb44f23b8c32588e332b2f0dd9cca902b926934b29b33`, is `running`, started `2026-12-03T17:07:05.1497148Z`.
- PID 48491 runs `python preprocess/crop.py --input-dir /data/pvis10k/train/012 --output-dir /outputs/train-crop/012 --extension .jpg`, under the original queue script.
- Latest captured progress: 67,329 / 105,732 (63.7%) at 12:35. A nearby inventory at 12:29 found 65,815 files and 5,944,212,002 image bytes; reads are asynchronous while the worker writes.
- D: free space was 74,917,404,672 bytes at 12:35. The host log had no `Traceback`, `ERROR`, crop-failed or warning matches in the inspected snapshot.
- Station 012's COCO annotation JSON and completion marker do not yet exist. Auditing its mutable files would be premature.

The worker was not stopped or restarted. The remaining queue is 016, 017, 018, 019, 020, 021, 029, 033 and 034. Storage planning from Phase 11.5 still leaves only a few GB above its uncertainty and 15 GB reserve allowances; recheck before any large audit or copy.

## Certified baseline

Stations 009 and 010 remain certified from existing evidence: 46,116 crop images, 291,857 annotation rows, 46,120 file-level recovery hashes and zero hash mismatches. The two audited source-instance counts are 126,804 / 126,806 retained (two official minimum-size exclusions). Their Phase 11.3/11.4 audit and recovery manifests were preserved; this phase did not reread the full 3.7 GB recovery trees while the crop worker was writing.

The frozen development source manifest was rehashed and matches expected SHA-256 `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c1de88cfe65c87`. Previous source-image verification covers 5,266 images and 1,578,541 annotations over twelve training stations. The previously reviewed seven near-duplicate candidates remain documented; no cross-split candidate pair was found. Station 033's earlier YOLO threshold-exploration exposure remains a limitation. No held-out test station was inspected.

## Release gate

Do not create a final release, full lineage hash or final twelve-station statistics until all crop commands succeed, all outputs are stable, all twelve independent audits pass and source/crop split inheritance is validated. Crop annotation rows include overlap replication and are not unique physical panel counts.
