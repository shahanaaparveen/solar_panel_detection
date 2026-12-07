"""Lazy MMDetection Mask R-CNN adapter; importing this module needs no MMDet.

The adapter loads only an explicitly registered, final-fit checkpoint whose
adjacent JSON manifest matches its bytes and panel role. It never substitutes
pretrained backbone weights or fixture files for a detector checkpoint.
"""
from __future__ import annotations

import json
import importlib.util
from pathlib import Path
from threading import RLock

from .model_manifest import sha256_file


class MMDetectionUnavailable(RuntimeError):
    """MMDetection environment or a verified checkpoint is not available."""


class MMDetectionMaskRCNNAdapter:
    FRAMEWORK = "mmdetection"
    ROLE = "panel_detection"

    def __init__(self, config_path: Path | None, checkpoint_path: Path, *, device="auto",
                 approved_root: Path | None = None):
        self.config_path = Path(config_path).expanduser() if config_path else None
        self.checkpoint_path = Path(checkpoint_path).expanduser()
        self.device = "cuda:0" if device == "auto" else device
        self.approved_root = Path(approved_root or checkpoint_path.parent).expanduser().resolve()
        self._model = None
        self._predict = None
        self._manifest = None
        self._lock = RLock()

    def _approved(self, path: Path, label: str) -> Path:
        resolved = path.resolve()
        try:
            resolved.relative_to(self.approved_root)
        except ValueError as exc:
            raise MMDetectionUnavailable(f"{label} must be inside the approved model artifact directory") from exc
        if not resolved.is_file():
            raise MMDetectionUnavailable(f"{label} is unavailable")
        return resolved

    def status(self) -> dict:
        if not self.config_path:
            return {"status": "MODEL_UNAVAILABLE", "reason": "MMDET_CONFIG_UNAVAILABLE"}
        if not self.config_path.is_file():
            return {"status": "MODEL_UNAVAILABLE", "reason": "MMDET_CONFIG_UNAVAILABLE"}
        if not self.checkpoint_path.is_file():
            return {"status": "MODEL_UNAVAILABLE", "reason": "CHECKPOINT_UNAVAILABLE"}
        if importlib.util.find_spec("mmdet") is None or importlib.util.find_spec("mmengine") is None:
            return {"status": "ENVIRONMENT_UNAVAILABLE", "reason": "MMDETECTION_RUNTIME_UNAVAILABLE"}
        try:
            self._manifest = self._read_manifest()
        except (ValueError, OSError, json.JSONDecodeError, MMDetectionUnavailable) as exc:
            return {"status": "MODEL_ERROR", "reason": "CHECKPOINT_MANIFEST_INVALID", "error": str(exc)}
        return {"status": "AVAILABLE", "reason": None}

    def capabilities(self) -> dict:
        return {"role": self.ROLE, "task": "instance_segmentation",
                "modalities": ["rgb"], "instance_masks": True,
                "multiple_components": True, "framework": self.FRAMEWORK}

    def _read_manifest(self) -> dict:
        checkpoint = self._approved(self.checkpoint_path, "Checkpoint")
        self._approved(self.config_path, "MMDetection config")
        manifest_path = checkpoint.with_suffix(".json")
        if not manifest_path.is_file():
            raise MMDetectionUnavailable("Checkpoint manifest is unavailable")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("Checkpoint manifest must be a JSON object")
        if manifest.get("role") != self.ROLE:
            raise ValueError("Checkpoint manifest role must be panel_detection")
        if manifest.get("framework") != self.FRAMEWORK:
            raise ValueError("Checkpoint manifest framework must be mmdetection")
        if manifest.get("architecture") != "Mask R-CNN ResNet-50 FPN":
            raise ValueError("Checkpoint manifest architecture is not the approved Mask R-CNN")
        if manifest.get("training_status") != "final_fit":
            raise MMDetectionUnavailable("Only a completed final_fit checkpoint can be loaded")
        expected = str(manifest.get("checkpoint_sha256", "")).lower()
        if len(expected) != 64 or expected != sha256_file(checkpoint):
            raise MMDetectionUnavailable("Checkpoint SHA-256 does not match its manifest")
        config_hash = str(manifest.get("config_sha256", "")).lower()
        if len(config_hash) != 64 or config_hash != sha256_file(self.config_path):
            raise MMDetectionUnavailable("MMDetection config SHA-256 does not match its manifest")
        class_names = manifest.get("class_names")
        if class_names != ["pv_panel"]:
            raise ValueError("Panel model class_names must be exactly ['pv_panel']")
        return manifest

    def load(self):
        with self._lock:
            if self._model is not None:
                return self
            if self.config_path is None:
                raise MMDetectionUnavailable("MMDetection config is unavailable")
            config = self._approved(self.config_path, "MMDetection config")
            checkpoint = self._approved(self.checkpoint_path, "Checkpoint")
            self._manifest = self._read_manifest()
            try:
                from mmengine.config import Config
                from mmdet.apis import inference_detector, init_detector
            except ImportError as exc:
                raise MMDetectionUnavailable("MMDetection runtime is not installed") from exc
            try:
                cfg = Config.fromfile(str(config))
                model_cfg = cfg.get("model", {})
                roi_head = model_cfg.get("roi_head", {})
                bbox_head = roi_head.get("bbox_head", {})
                mask_head = roi_head.get("mask_head", {})
                if "MaskRCNN" not in str(model_cfg.get("type", "")):
                    raise ValueError("Configured model type is not MaskRCNN")
                if int(bbox_head.get("num_classes", -1)) != 1 or int(mask_head.get("num_classes", -1)) != 1:
                    raise ValueError("Configured bbox/mask heads must each define one class")
                self._model = init_detector(str(config), str(checkpoint), device=self.device)
                model_classes = ((getattr(self._model, "dataset_meta", None) or {}).get("classes")
                                 or getattr(self._model, "CLASSES", None))
                if tuple(model_classes or ()) != tuple(self._manifest["class_names"]):
                    raise ValueError("Loaded checkpoint class mapping does not match the manifest")
            except ValueError as exc:
                self._model = None
                raise MMDetectionUnavailable(f"MMDetection config/checkpoint validation failed: {exc}") from exc
            except Exception as exc:
                self._model = None
                raise MMDetectionUnavailable(f"MMDetection model initialization failed: {type(exc).__name__}") from exc
            self._predict = inference_detector
            return self

    @property
    def manifest(self):
        if self._manifest is None:
            self._manifest = self._read_manifest()
        return self._manifest

    def predict(self, image_bgr):
        """Run one tile and return normalized raw instance fields without resizing masks."""
        self.load()
        with self._lock:
            sample = self._predict(self._model, image_bgr)
        instances = getattr(sample, "pred_instances", None)
        if instances is None:
            raise ValueError("MMDetection output is missing pred_instances")
        boxes = self._numpy(getattr(instances, "bboxes", None))
        scores = self._numpy(getattr(instances, "scores", None))
        labels = self._numpy(getattr(instances, "labels", None))
        masks_obj = getattr(instances, "masks", None)
        if hasattr(masks_obj, "to_ndarray"):
            masks = masks_obj.to_ndarray()
        else:
            masks = self._numpy(masks_obj)
        if boxes is None or scores is None or labels is None or masks is None:
            raise ValueError("MMDetection output must include boxes, scores, labels and instance masks")
        if not (len(boxes) == len(scores) == len(labels) == len(masks)):
            raise ValueError("MMDetection instance output arrays have inconsistent lengths")
        return [{"bbox_xyxy": boxes[i].tolist(), "confidence": float(scores[i]),
                 "class_id": int(labels[i]), "mask": masks[i]} for i in range(len(scores))]

    @staticmethod
    def _numpy(value):
        if value is None:
            return None
        if hasattr(value, "detach"):
            value = value.detach()
        if hasattr(value, "cpu"):
            value = value.cpu()
        if hasattr(value, "numpy"):
            value = value.numpy()
        import numpy as np
        return np.asarray(value)

    def close(self):
        with self._lock:
            self._model = None
            self._predict = None
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except ImportError:
            pass

