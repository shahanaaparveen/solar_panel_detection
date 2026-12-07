# Model asset onboarding

This guide defines the files and checks required before Solar Inspect can report a model role as ready. It does not approve or infer class names. The training owner must provide the actual ordered labels from the dataset and checkpoint.

## Artifact layout

Run the backend from `backend/`. The default role paths are:

```text
backend/models/
  panel_detection.pt
  panel_detection.json
  rgb_defects.pt
  rgb_defects.json
  thermal_defects.pt
  thermal_defects.json
```

The JSON filename must exactly match its checkpoint basename. Alternative paths can be supplied with `PANEL_MODEL_PATH`, `RGB_MODEL_PATH`, and `THERMAL_MODEL_PATH` in `backend/.env`. Do not point two roles at one checkpoint unless the trained task, class contract, and preprocessing truly support both roles; normally each role has its own artifact.

## Required role contracts

| Registry role | Modality | Output contract | Classes |
| --- | --- | --- | --- |
| `panel_detection` | RGB | Panel bounding box or supported segmentation output, class ID/name, confidence, image coordinates | Exactly the panel classes in that checkpoint's training labels. The panel detector cannot be a defect model. |
| `rgb_defect_detection` | RGB | Visible defect bounding box/polygon, class ID/name, confidence | Only the RGB defect classes in its verified labels. |
| `thermal_defect_detection` | Thermal | Thermal anomaly bounding box/polygon, class ID/name, confidence | Only classes in its verified thermal labels. Grayscale imagery is not calibrated temperature. |

Use contiguous YOLO class IDs starting at 0. `class_names` is an ordered list: index `i` names class ID `i`. The manifest list must match the checkpoint's `model.names` exactly. Never guess or rename model classes during onboarding.

## Manifest contract

Each manifest must provide all fields enforced by `backend/vision/models/model_manifest.py`:

```json
{
  "model_id": "<stable-artifact-id>",
  "role": "<panel_detection|rgb_defect_detection|thermal_defect_detection>",
  "model_type": "<actual-detection-or-segmentation-type>",
  "architecture": "<actual-framework-architecture-and-size>",
  "version": "<immutable-model-version>",
  "modality": "<rgb-or-thermal>",
  "task": "<detect-or-segment>",
  "checkpoint_path": "<matching-checkpoint-filename>.pt",
  "sha256": "<64-hex-characters-computed-from-checkpoint>",
  "class_ids": [0],
  "class_names": ["<actual-label-at-id-0>"],
  "training_dataset_version": "<immutable-dataset-version>",
  "training_image_dimensions": [640, 640],
  "preprocessing": {
    "color_space": "<rgb-or-grayscale>",
    "imgsz": 640,
    "normalization": "ultralytics_uint8_to_0_1"
  },
  "confidence_threshold": 0.25,
  "nms_threshold": 0.5,
  "evaluation_metrics": {
    "validation_report": "<versioned-report-path-or-id>",
    "test_report": "<independent-held-out-report-path-or-id>"
  },
  "training_timestamp": "<ISO-8601-UTC>",
  "deployment_timestamp": "<ISO-8601-UTC>"
}
```

Replace every placeholder with evidence from the training and release artifacts. If an independent test report is unavailable, say so in the artifact handoff; do not copy training metrics into the test field. Confidence and NMS values are operating configuration, not accuracy claims. Environment overrides can change role settings; record those overrides in deployment configuration and use the same settings for the deployed smoke test.

## Dataset structure

Keep each role dataset version immutable and separate. The usual detection layout is:

```text
datasets/<role>/<dataset-version>/
  data.yaml
  split_manifest.json
  images/
    train/...
    val/...
    test/...
  labels/
    train/...
    val/...
    test/...
```

`data.yaml` must define `path`, `train`, `val`, optional `test`, and `names` exactly as used to train that role. Each image has a same-stem YOLO label file. Detection rows are `class_id cx cy width height`, normalized to `[0,1]`; segmentation rows contain the class ID followed by normalized polygon coordinates. An empty label file is a verified negative image; a missing label is not automatically a negative.

The split manifest must include `dataset_version` and `train`, `val`, and `test` lists. Each row records the image path and a group ID such as site, flight, or inspection session. Keep all images from a group in a single split. The three role training commands reject overlap among declared groups and only pass train/validation YAML inputs to Ultralytics. Verify that the manifest exactly corresponds to the YAML/dataset paths before running; keep the test set untouched for final evaluation.

Audit labels, corruption, missing labels, duplicate content, class balance, image dimensions, and leakage before training. The existing application uploads are not a substitute for this dataset.

## Train, validate, evaluate

From `backend/`, train one role at a time with a verified pretrained source:

```powershell
python -m training.train_panel_detection --data ..\datasets\panel_detection\v1\data.yaml --split-manifest ..\datasets\panel_detection\v1\split_manifest.json --pretrained yolo26s.pt --name panel_v1
python -m training.train_rgb_defects --data ..\datasets\rgb_defects\v1\data.yaml --split-manifest ..\datasets\rgb_defects\v1\split_manifest.json --pretrained yolo26s.pt --name rgb_v1
python -m training.train_thermal_defects --data ..\datasets\thermal_defects\v1\data.yaml --split-manifest ..\datasets\thermal_defects\v1\split_manifest.json --pretrained yolo26s.pt --imgsz 640 --name thermal_v1
```

Review the training run's validation curves and error examples. Select confidence thresholds using validation only. Once each best checkpoint and its manifest are placed under `models/`, verify the files and perform role-specific smoke tests:

```powershell
python scripts/validate_models.py --image panel_detection=..\datasets\smoke\panel.jpg --image rgb_defect_detection=..\datasets\smoke\rgb.jpg --image thermal_defect_detection=..\datasets\smoke\thermal.png --output ..\reports\model-validation.json
```

Require all three roles to report `VALID` and each supplied smoke test to report `PASSED`. Then check `GET /api/models/readiness` and `/api/health`; readiness alone does not prove performance.

Run final evaluation for each role on its untouched test split, using the existing evaluator's dataset manifest and site/flight holdout checks. Example:

```powershell
python scripts/evaluate_models.py --model-role thermal_defect_detection --images-dir ..\datasets\thermal_defects\v1\images\test --labels-dir ..\datasets\thermal_defects\v1\labels\test --dataset-manifest ..\datasets\thermal_defects\v1\test_manifest.json --split test --require-site-holdout --output ..\reports\thermal-test.json
```

Store validation and test reports with dataset/model versions, per-class metrics, confusion matrix, PR curve, FP/FN examples, latency, and split provenance. Do not claim an 80% target unless a named metric for a named role reaches it on that independent labeled test split.

## Current checkout state

All three checkpoints are currently absent. The thermal JSON in `backend/models/` is metadata for an unverified absent checkpoint and is not an onboarded artifact. No role is ready until the checkpoint checksum, manifest, class mapping, load, and real image smoke test all pass.
