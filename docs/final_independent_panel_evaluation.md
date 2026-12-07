# Final independent panel evaluation

## Dataset and leakage controls

The publisher's official test stations are 004, 005, 006, 013, 022, 024, 028, 030, 031 and 032. Station 024 was already used for diagnostics and is permanently excluded from the final independent nine-station result. The final set is 004/005/006/013/022/028/030/031/032 (4,715 source images and 1,917,368 annotations per publisher manifest). The training stations include 009, 010, 012, 016, 017, 018, 019, 020, 021, 029, 033 and 034; station 033 is train, not official test. Station-disjoint validation uses only train stations.

All nine final archives now pass full publisher-size, SHA-256, ZIP CRC, content and extraction checks. No final test prediction or metric has been inspected or scored. The archives are sealed for one eventual frozen independent evaluation. See [the Phase 7 data report](phase7_data_readiness_report.md) and external `D:\SolarInspectTraining\reports\phase7_archive_verification_final.json` for acquisition evidence.

## Frozen model and evaluation state

There is no segmentation checkpoint, so checkpoint hash, final mask predictions, and independent segmentation metrics are **not applicable/not run**. The extant YOLO box pilot has validation-only threshold exploration; threshold 0.002 had the highest F1 among tested station-033 cutoffs but remained poor (P=0.425756, R=0.216332, F1=0.286891, 5,449 FP and 14,635 FN). It is not evidence for segmentation and must not be described as a production model. No final-test tuning is allowed.

## Acceptance procedure when assets and compute exist

1. Verify every final archive against publisher bytes, SHA-256, ZIP CRC, station manifest, referenced images and extraction counts.
2. Freeze source commit, environment lock, training stations, checkpoint hashes, config and model registry manifest.
3. Choose thresholds and postprocessing using station-disjoint training validation only; preserve the exact upstream tile/stitch protocol for baseline comparison.
4. Remove 024 from a reviewed evaluator copy; use a new output directory and score each final station once.
5. Report per-station plus aggregate COCO instance AP/AR, mask IoU/boundary metrics, split/merge review, latency and peak memory. Include degraded/empty prediction behavior and confidence calibration.
6. Publish actual commands, hashes, logs, and deviations. Do not claim readiness if data, checkpoint, or independent evaluation is missing.
