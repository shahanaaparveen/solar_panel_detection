# Phase 13 MMDetection adapter

`backend/vision/models/mmdetection_adapter.py` implements a lazy `MMDetectionMaskRCNNAdapter`. Importing the module does not import `mmdet`, `mmengine`, `mmcv` or Torch. `load()` imports `init_detector`/`inference_detector` only when a panel model is requested. The adapter exposes readiness, capabilities, load, tile inference, manifest metadata and cleanup. It accepts only the `panel_detection` role, `Mask R-CNN ResNet-50 FPN`, `pv_panel` class mapping, a `final_fit` checkpoint manifest, checkpoint SHA-256 and config SHA-256; config/checkpoint paths must resolve under the approved artifact directory. It never substitutes the ImageNet backbone initializer.

`PANEL_MODEL_FRAMEWORK=mmdetection`, `PANEL_MODEL_PATH` and `PANEL_MMDET_CONFIG` select this branch. The default remains Ultralytics. Do not set the production selector until the sidecar and approved files are present. The current host has no MMDetection runtime and there is no trained checkpoint, so the adapter has not loaded a genuine model. Readiness is `MODEL_UNAVAILABLE`/`ENVIRONMENT_UNAVAILABLE`, with reason codes exposed through the registry.

Inference validates the loaded config's MaskRCNN type and single-class bbox/mask heads and checks loaded checkpoint class metadata against the manifest. It passes BGR tiles to the MMDetection API, reads `pred_instances` boxes/scores/labels/masks, rejects malformed outputs and converts each actual mask using the shared original-frame polygon converter. The output mask dimensions must match the source tile; no undocumented resize is inserted. MMDetection API shape compatibility is based on upstream v3 APIs but has not been executed in a compatible runtime.

Minimal checkpoint sidecar example (values are required evidence, not current project values):

```json
{
  "role": "panel_detection",
  "framework": "mmdetection",
  "architecture": "Mask R-CNN ResNet-50 FPN",
  "training_status": "final_fit",
  "version": "<immutable-run-version>",
  "checkpoint_sha256": "<64-hex-checkpoint-hash>",
  "config_sha256": "<64-hex-config-hash>",
  "class_names": ["pv_panel"]
}
```

This sidecar is integrity/provenance metadata and is not a cryptographic attestation of training. Operators must cross-check it against the signed training run manifest and released dataset manifest.
