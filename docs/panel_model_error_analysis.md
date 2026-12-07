# Panel detector error analysis

## Evidence scope

The available run is a YOLO11n **box detection** pilot. It is not a mask model. The only publisher test archive locally available to that run is station 024, which has already been used for diagnosis and must not be counted as the fresh final test. The existing report records 7,755 FP and 8,214 FN at confidence 0.10 on 84 images. It includes prediction boxes and per-error image IDs, but stores no image crops or segmentation polygons for the error rows.

The diagnostic run was reproduced to `D:\SolarInspectTraining\reports\pvis10k_panel_896_test_reproduction_station024.json`. All metric and error counts exactly match the existing saved report. Mean latency was 815.6 ms/image versus 798.6 ms/image in the prior run; timing varied while the metric output remained identical.

Image-driven inspection is available in [the diagnostic overlay sheet](evidence/pvis10k_station024_diagnostic_error_patches.png), derived from PVIS-10K station 024 (CC BY 4.0). Lime outlines are source polygons; red boxes are false-positive predictions; orange boxes are missed source boxes. This sampled view shows several unmatched predictions over visible panel surfaces and missed objects in bright, tightly packed module rows. The evidence supports an initial category of **localization/instance separation on dense arrays**, with bright reflections present in several missed examples. It does not establish that reflections caused the misses. The sample is from station 024 and remains diagnostic only. A broader, adjudicated review is still needed before using these categories for model changes.

The report also shows severe concentration: images `DJI_20251125112551_0078_V.jpg`, `...0076_V.jpg`, `...0071_V.jpg`, `...0081_V.jpg` each have 386–499 FP, while `...0140_V.jpg`, `...0141_V.jpg`, `...0139_V.jpg`, and `...0104_V.jpg` each have 383–387 FN.

## Next review procedure

1. Draw source image, source instance polygons, publisher boxes, predictions and confidence values in separate colors.
2. Sample high-confidence FP, high-IoU-but-not-0.5 FP, and missed source instances across different stations, not just one frame sequence.
3. Review each crop at native resolution. Record observed cause, whether the source annotation is questionable, and whether a tile edge or image boundary is involved.
4. Keep all error review used for tuning on official training/validation stations. Reserve the nine untouched official test stations for one frozen evaluation.

## Known data/model mismatch

The training pipeline converts COCO boxes to YOLO boxes and drops source segmentation polygons. It trains and evaluates box detection. Its reported AP and F1 do not assess the panel-instance boundaries needed for segmentation, mapping footprints, or area measurements. The PVIS annotation unit is one physical PV component; confirm that this matches the application's intended “panel” granularity before using the dataset as production validation.
