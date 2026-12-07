# Phase 11.1 crop recovery report

Status at 2026-12-04 09:39 IST: recovery copies for stations 009 and 010 are verified; station 012 regeneration remains active; nine further stations are queued in the same worker. No crop process was restarted or duplicated.

The running Docker container is `solar-inspect-phase11-crop-recovery-v2` (`ffcd5f771952`). Its process is `python preprocess/crop.py --input-dir /data/pvis10k/train/012 --output-dir /outputs/train-crop/012 --extension .jpg`. The latest container log count was 20,118 / 105,732 (19.0%); the output tree was about 1.7 GB. Container state was running. D: had about 79.4 GB free. The dataset mount is read-only; output is under `D:\SolarInspectData\phase11_2026-12-03\official_crops_v2\train-crop`.

The full SHA-256 comparison of recovery files against the previously audited v1 source completed: 009 has 6,266 files (6,264 tile images); 010 has 39,854 files (39,852 tile images). Every file was verified and there were zero mismatches. Manifest: `D:\SolarInspectTraining\manifests\phase11_1_recovery_file_manifest.jsonl`; SHA-256 `267ab74c03cc5263e726e93b8ca2170f1d5887edc42aab13f89518fe69862f46`. Summary: `D:\SolarInspectTraining\manifests\phase11_1_recovery_file_manifest.summary.json`.

Prior independent crop audits remain the source audit evidence: station 009 has 39,891 crop annotations from 16,697 source annotations, no omissions or structural issues; station 010 has 251,966 crop annotations from 110,109 source annotations. Its only two unretained IDs (69930, 85054) are documented upstream minimum-size filters. The copied COCO files are covered by the recovery file hashes.

No station is treated as complete based on a partial output. The active worker must finish 012 and its per-station queue before the remaining nine stations can be audited. Do not infer completion from existing partial files.
