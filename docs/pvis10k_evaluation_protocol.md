# PVIS-10K evaluation protocol

## Frozen split rules

- Fit and all model selection use only official `train` stations.
- Current pilot fit stations are 009 and 018; validation is station 033, also from the official train partition, but held out from fitting. This is one validation station and does not measure all train-site variability.
- Station 024 has already been inspected and evaluated. It is diagnostic only and must never be called the final independent test.
- Fresh final test comprises the other nine official test stations: 004, 005, 006, 013, 022, 028, 030, 031 and 032. Do not tune thresholds, preprocessing, tiling or model selection on these stations.
- Keep flight/image groups intact where publisher metadata permits. The available source split manifest verifies station separation; it does not verify flight-level separation. Report this limitation.

## Required provenance

For every run record the source release and station IDs, publisher archive SHA-256, exact image and annotation counts, conversion/audit version, class mapping, checkpoint SHA-256, code revision, environment and framework versions, inference device, image/tile size, overlap, merge/NMS settings, confidence threshold, max detections, latency distribution, and output report path. Save predictions before computing metrics. Use fresh output directories for changed parameters.

## Metrics and error review

Report precision, recall, F1 at a confidence threshold selected on validation, AP50, AP50:95, counts of false positives and false negatives, and per-station metrics. For mask-capable systems, report COCO segmentation AP and boundary/coverage metrics separately from box AP. State max-detection and NMS settings. Inspect image overlays for both false positives and false negatives; error labels must follow visible evidence and include an `uncertain` category when the image cannot resolve the cause.

Run the fixed threshold sweep on validation only. Freeze the chosen operating threshold before loading any final-test images. Do not use station 024 to choose a replacement threshold because it is a previously seen diagnostic site.

## Current baseline evidence

Checkpoint SHA-256: `86e4b98fbce4e07fa3ed59b3f844fa058de1fd253f9655a4db9c96a43e097b97` (YOLO11n, 896 px, CPU, 10 epochs; see the Phase 3 training metadata). Existing validation uses station 033. The original sweep covered 0.10–0.50; Phase 4 coarse and fine sweeps on saved station-033 predictions tested 0.001/0.002/0.003/0.004/0.005/0.01/0.02/0.05/0.075 plus 0.10–0.50. Confidence 0.002 had the highest F1 among these tested values (P=0.4258, R=0.2163, F1=0.2869, 5,449 FP / 14,635 FN). This is the selected operating candidate for the frozen evaluation, but its recall and precision are inadequate for production. Reports: `D:\SolarInspectTraining\reports\pvis10k_panel_896_validation_low_confidence_sweep_phase4.json` and `D:\SolarInspectTraining\reports\pvis10k_panel_896_validation_fine_confidence_sweep_phase4.json`. Existing station-024 report at historical confidence 0.10 has box AP50 0.6098, AP50:95 0.3945, precision 0.6181, recall 0.6044, F1 0.6112, 7,755 FP and 8,214 FN over 84 images. Its exact rerun reproduced all metrics/counts and mean CPU latency was 815.6 ms/image. These are diagnostic box metrics, not mask metrics and not independent final-test results.

## Reproduction commands

```powershell
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m backend.training.evaluate_pvis10k `
  --checkpoint 'D:\SolarInspectTraining\runs\pvis10k_panel_896_cpu_v1\weights\best.pt' `
  --dataset 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2' `
  --split val --imgsz 896 --batch 4 --confidence 0.10 `
  --output 'D:\SolarInspectTraining\reports\pvis10k_panel_896_validation_phase4.json'

# Calibration from saved validation predictions; does not run inference or alter weights
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m backend.training.calibrate_pvis10k_confidence `
  --validation-report 'D:\SolarInspectTraining\reports\pvis10k_panel_896_validation.json' `
  --dataset 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2' `
  --thresholds 0.001 0.005 0.01 0.02 0.05 0.075 `
  --output 'D:\SolarInspectTraining\reports\pvis10k_panel_896_validation_low_confidence_sweep_reproduction.json'

# Fine sweep around the best coarse result
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m backend.training.calibrate_pvis10k_confidence `
  --validation-report 'D:\SolarInspectTraining\reports\pvis10k_panel_896_validation.json' `
  --dataset 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2' `
  --thresholds 0.002 0.003 0.004 `
  --output 'D:\SolarInspectTraining\reports\pvis10k_panel_896_validation_fine_confidence_sweep_reproduction.json'
```

Use `--split test` only on a final, fresh nine-station prepared dataset after freezing the model and all settings. That output must be clearly named `final9` and include all nine station IDs.
