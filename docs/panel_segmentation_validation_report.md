# Panel instance-segmentation validation report

**Status: NOT RUN — no segmentation checkpoint or mask predictions exist.** Mask AP50, mask AP50:0.95, mask IoU and Dice are therefore unavailable; there is no result that can be compared to the 80% goal.

The previous Solar Inspect pilot is a YOLO11n **box detector**, not a segmentation model. Its recorded station-033 validation and station-024 diagnostic metrics in the Phase 4 reports remain box metrics and cannot stand in for mask evaluation. Station 024 is already diagnostic-only; it is excluded from the final nine-station evaluation. Station 033 belongs to the official training partition and was used in previous YOLO threshold exploration.

For a genuine candidate, evaluate polygon/mask predictions with the official COCO instance-segmentation protocol per validation station. Predeclare class mapping, image/tile preprocessing, stitching and suppression, confidence operating point, maximum detections and metric definitions. Save raw evaluation JSON and a station-level summary. Do not read final test predictions before the checkpoint and config freeze.
