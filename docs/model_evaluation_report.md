# Model evaluation report

**Status:** An external, evaluation-only RGB panel box pilot has reproducible validation and station-024 diagnostic evidence. Station 024 has been inspected and is excluded from the fresh final test; nine official test stations remain to be evaluated. No model is registered or marked ready by the application. RGB defects and thermal anomalies have no usable checkpoints.

## Results by role

| Role | Model/version | Dataset/split | Images / objects | Precision | Recall | F1 | AP50 | AP50:95 | Latency | 80% target |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| Panel detection pilot (not deployed) | YOLO11n, 896px, epoch-9 best | PVIS-10K 1.0.0; station 024, diagnostic only (exclude from final test) | 84 / 20,766 | 0.6181 | 0.6044 | 0.6112 | 0.6098 | 0.3945 | 816 ms / image reproduced (CPU, batch 4) | Not met |
| RGB defect detection | None verified | None available | 0 / 0 | N/A | N/A | N/A | N/A | N/A | N/A | Not measured |
| Thermal anomaly detection | None verified | None available | 0 / 0 | N/A | N/A | N/A | N/A | N/A | N/A | Not measured |

The original validation sweep covered thresholds 0.10–0.50 and chose 0.10. Phase 4 completed coarse and fine sweeps on saved station-033 predictions; 0.002 has the highest F1 among tested thresholds (P 0.4258, R 0.2163, F1 0.2869, 5,449 FP / 14,635 FN). This candidate remains poor in recall. The station-024 evaluation at historical threshold 0.10 is diagnostic only; it recorded 12,552 true positives, 7,755 false positives and 8,214 false negatives (20,766 ground-truth boxes). Its exact rerun reproduces all counts/metrics. Reports: `D:\SolarInspectTraining\reports\pvis10k_panel_896_test.json`, `D:\SolarInspectTraining\reports\pvis10k_panel_896_test_reproduction_station024.json`, `D:\SolarInspectTraining\reports\pvis10k_panel_896_validation.json`, and the Phase 4 sweeps under `D:\SolarInspectTraining\reports\pvis10k_panel_896_validation_*confidence_sweep_phase4.json`.

Checkpoint SHA-256: `86e4b98fbce4e07fa3ed59b3f844fa058de1fd253f9655a4db9c96a43e097b97`. PVIS split-manifest SHA-256: `8eb4c0e0f2c8b7ba46020c7cb72fe89fd4fde4e0d81c18aa5b26c167f8bd39bf`. Pretrained YOLO11n initialization SHA-256: `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`. Training used Python 3.11.15, PyTorch 2.11.0+cpu, torchvision 0.26.0+cpu and Ultralytics 8.4.222 on CPU. The pilot is one small same-city station subset and does not establish operational accuracy or broad generalization.

The browser e2e uses real images for upload and safe pairing behavior, but is not a model accuracy evaluation. It confirms the app keeps all three model roles unavailable and emits no fabricated findings when weights are missing.

## Thermal manifest claims (unverified; not results)

`backend/models/thermal_defects.json` records these values:

| Manifest label | Recorded values | Why not accepted as evidence |
| --- | --- | --- |
| `public_val_roboflow_v32_colab` | P=.459, R=.288, AP50=.294, AP50:95=.087 | No source artifact, exact split manifest, image/label set, tool versions or prediction output available to reproduce. |
| `public_test_roboflow_v32_77imgs_colab` | P=.307, R=.452, AP50=.264, AP50:95=.072 | The name suggests 77 images, but no independent dataset or evaluation artifacts are present; holdout provenance cannot be checked. |
| `checkpoint_internal_train_metrics` | P=.44778, R=.27957, mAP50=.28932, mAP50:95=.08727 | No checkpoint or training run is present to tie the values to a model hash. |

The manifest itself lists guessed/unverified metadata. The checkpoint `backend/models/thermal_defects.pt` is missing, so its expected SHA-256 cannot be checked. These figures do not establish a baseline and are not used to claim model readiness or target attainment.

## Reproduction command when assets arrive

From `backend/`, after a valid model manifest and independently labeled group-held-out dataset are supplied:

```powershell
python scripts/evaluate_models.py --model-role thermal_defect_detection --images-dir ..\datasets\thermal_defects\v1\images\test --labels-dir ..\datasets\thermal_defects\v1\labels\test --dataset-manifest ..\datasets\thermal_defects\v1\test_manifest.json --split test --require-site-holdout --output ..\reports\thermal-test.json
```

Use the role-appropriate command and dataset for each model. Archive the raw metric JSON and report with checkpoint SHA-256, model manifest, dataset version, split counts and group provenance. Never tune a threshold on the test output.
