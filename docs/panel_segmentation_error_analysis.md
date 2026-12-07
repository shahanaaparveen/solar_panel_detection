# Panel segmentation error analysis

**Status: NOT AVAILABLE — no segmentation predictions were produced.** There are no genuine false-positive, false-negative, merge, split, boundary or per-panel errors to inspect. No validation overlays are claimed.

The existing YOLO pilot has separate box-detection diagnostic reports. Those can inform future dataset and inference review but are not segmentation error analysis. The official PVIS-10K labels describe one physical PV component per instance and may contain multiple polygon fragments within an instance; error review must preserve that distinction.

After a segmentation candidate is trained, save validation-only panels showing the source image, ground-truth polygons, predicted masks/boxes, confidence, instance IDs and error labels. Review dense arrays, adjacent modules, edge-cut panels, small panels and tile seams. Freeze the model and postprocessing before opening any final-test predictions.
