# Phase 8 validation report

**Status: BLOCKED; no model predictions or metrics exist.** Training data audit/crops, compatible GPU training, a genuine checkpoint and validation inference are prerequisites. No official test predictions have been generated or inspected.

The planned validation station is 033, kept separate from fit stations 009/018 by source station. Because station 033 was used previously for YOLO box-detector threshold exploration, any Phase 8 result there must be described as development validation with prior site exposure, not an independent unbiased test. Reproducible validation should report box precision/recall/F1/AP50/AP50:0.95; mask AP50/AP50:0.95; per-instance IoU/Dice; per-image and per-station aggregates; inference time/throughput; CPU/GPU memory; and checkpoint size. Include stratified error review for dense arrays, small modules, occlusion, perspective, shadow/reflection, roof confusion, image edges, merged instances and split instances.

Do not populate metric fields until actual model output is evaluated against station 033 COCO labels using the declared evaluator and frozen settings. Keep visual ground truth and predictions in external run directories. The nine official held-out stations are reserved for a later frozen final evaluation and are not used for development choices.
