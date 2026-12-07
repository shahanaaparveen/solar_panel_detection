"""Thread-safe, role-specific lazy model cache."""
from threading import RLock
from time import perf_counter
import os
from .model_manifest import load_manifest, sha256_file
from ..config import MODEL_CONFIGS


class ModelUnavailable(RuntimeError):
    pass


class ModelLoadError(ModelUnavailable):
    pass


class ModelRegistry:
    def __init__(self, configs=None):
        self.configs = configs or MODEL_CONFIGS
        self._models = {}
        self._errors = {}
        self._lock = RLock()

    @staticmethod
    def _names(raw):
        if isinstance(raw, dict):
            return {int(k): str(v) for k, v in raw.items()}
        if isinstance(raw, (list, tuple)):
            return {i: str(v) for i, v in enumerate(raw)}
        return {}

    @staticmethod
    def _settings(role, config, manifest):
        """Resolve one inference contract: explicit env, then manifest, then safe defaults."""
        prefix = {
            "panel_detection": "PANEL",
            "thermal_defect_detection": "THERMAL",
            "rgb_defect_detection": "RGB",
        }.get(role, role.upper())
        preprocessing = manifest.get("preprocessing") or {}
        if not isinstance(preprocessing, dict):
            raise ValueError("Manifest preprocessing must be an object")

        def choose(env_suffix, manifest_value, fallback, cast):
            raw = os.getenv(f"{prefix}_{env_suffix}")
            value = raw if raw not in (None, "") else manifest_value
            return fallback if value in (None, "") else cast(value)

        manifest_size = preprocessing.get("imgsz")
        if manifest_size is None:
            dims = manifest.get("training_image_dimensions")
            if isinstance(dims, (list, tuple)) and len(dims) == 2 and dims[0] == dims[1]:
                manifest_size = dims[0]
        image_size = choose("IMAGE_SIZE", manifest_size, config.image_size, int)
        confidence = choose("CONFIDENCE", manifest.get("confidence_threshold"), config.confidence, float)
        nms_iou = choose("IOU", manifest.get("nms_threshold"), config.iou, float)
        task = choose("TASK", manifest.get("task"), config.task, str)
        version = choose("MODEL_VERSION", manifest.get("version"), config.version, str)
        color_space = choose(
            "COLOR_SPACE",
            preprocessing.get("color_space"),
            "grayscale" if config.modality == "thermal" else "rgb",
            str,
        ).strip().lower().replace("-", "_")
        normalization = choose(
            "NORMALIZATION", preprocessing.get("normalization"), "ultralytics_uint8_to_0_1", str,
        ).strip().lower()
        if color_space in {"gray", "grey", "grayscale", "bgr_to_gray_to_bgr", "rgb_to_gray_to_rgb"}:
            color_space = "grayscale"
        elif color_space != "rgb":
            raise ValueError(f"Unsupported model color_space: {color_space!r}")
        if normalization in {"uint8_to_0_1", "uint8_0_1"}:
            normalization = "ultralytics_uint8_to_0_1"
        if normalization != "ultralytics_uint8_to_0_1":
            raise ValueError(f"Unsupported model normalization: {normalization!r}")
        if image_size <= 0:
            raise ValueError("Model image size must be a positive integer")
        if not 0.0 <= confidence <= 1.0:
            raise ValueError("Model confidence threshold must be in [0, 1]")
        if not 0.0 <= nms_iou <= 1.0:
            raise ValueError("Model NMS IoU must be in [0, 1]")
        if task not in {"detect", "segment", "pose", "obb", "classify"}:
            raise ValueError(f"Unsupported model task: {task!r}")
        return {
            "image_size": image_size,
            "confidence": confidence,
            "nms_iou": nms_iou,
            "color_space": color_space,
            "task": task,
            "version": version,
            "normalization": normalization,
        }

    def get(self, role):
        if role not in self.configs:
            raise ModelUnavailable(f"Unknown model role: {role}")
        with self._lock:
            config = self.configs[role]
            if role in self._models:
                return self._models[role]
            if role in self._errors:
                raise ModelLoadError(f"Unable to load model role '{role}': {self._errors[role]}")
            if config.framework not in {"ultralytics", "mmdetection"}:
                raise ModelUnavailable(f"Unsupported model framework for role '{role}': {config.framework}")
            if config.framework == "mmdetection":
                if role != "panel_detection":
                    raise ModelUnavailable("MMDetection Mask R-CNN is supported only for panel_detection")
                from .mmdetection_adapter import MMDetectionMaskRCNNAdapter, MMDetectionUnavailable
                adapter = MMDetectionMaskRCNNAdapter(
                    config.inference_config, config.path, device=config.device,
                    approved_root=config.path.parent,
                )
                state = adapter.status()
                if state["status"] == "MODEL_UNAVAILABLE":
                    raise ModelUnavailable(state["reason"])
                if state["status"] == "ENVIRONMENT_UNAVAILABLE":
                    raise ModelUnavailable(state["reason"])
                if state["status"] != "AVAILABLE":
                    self._errors[role] = state.get("error", state["reason"])
                    raise ModelLoadError(f"Unable to load model role '{role}': {self._errors[role]}")
                try:
                    manifest = adapter.manifest
                    adapter.load()
                    settings = {"image_size": config.image_size, "confidence": config.confidence,
                                "nms_iou": config.iou, "color_space": "rgb", "task": "segment",
                                "version": manifest.get("version", config.version),
                                "normalization": "mmdetection_test_pipeline"}
                    entry = {"model": adapter, "names": {0: "pv_panel"}, "manifest": manifest,
                             "config": config, "target_class_ids": {0},
                             "sha256": manifest["checkpoint_sha256"], "settings": settings,
                             "framework": "mmdetection", "inference_lock": RLock()}
                    self._models[role] = entry
                    return entry
                except ModelUnavailable:
                    raise
                except Exception as exc:
                    self._errors[role] = str(exc)
                    raise ModelLoadError(f"Unable to load model role '{role}': {exc}") from exc
            if not config.path.is_file():
                raise ModelUnavailable(f"Model weights unavailable for role '{role}'")
            try:
                manifest = load_manifest(config.path)
                if manifest.get("modality") and manifest["modality"] != config.modality:
                    raise ValueError(f"Manifest modality {manifest['modality']!r} does not match role modality {config.modality!r}")
                settings = self._settings(role, config, manifest)
                from ultralytics import YOLO
                model = YOLO(str(config.path), task=settings["task"])
                names = self._names(getattr(model, "names", None))
                if not names:
                    raise ValueError("Model metadata does not provide class names")
                declared = manifest.get("class_names")
                if declared is not None:
                    if isinstance(declared, list):
                        declared_names = {idx: str(name) for idx, name in enumerate(declared)}
                    elif isinstance(declared, dict):
                        declared_names = {int(idx): str(name) for idx, name in declared.items()}
                    else:
                        raise ValueError("Manifest class_names must be a list or class-ID mapping")
                    if declared_names != names:
                        raise ValueError("Manifest class_names ID mapping does not match model.names")
                declared_ids = manifest.get("class_ids")
                if declared_ids is not None and set(map(int, declared_ids)) != set(names):
                    raise ValueError("Manifest class_ids do not match model.names")
                target_ids = set(map(int, manifest.get("target_class_ids", [])))
                target_names = set(map(str, manifest.get("target_classes", [])))
                if target_names:
                    target_ids.update(class_id for class_id, name in names.items() if name in target_names)
                    if target_names - set(names.values()):
                        raise ValueError("Manifest target_classes do not match model.names")
                if role == "panel_detection" and not target_ids and len(names) == 1:
                    target_ids = set(names)
                if any(class_id not in names for class_id in target_ids):
                    raise ValueError("Manifest target_class_ids do not match model.names")
                checkpoint_sha256 = sha256_file(config.path)
                expected_sha256 = manifest.get("sha256")
                if expected_sha256 and expected_sha256.lower() != checkpoint_sha256:
                    raise ValueError(f"Checkpoint SHA-256 mismatch: expected {expected_sha256}, got {checkpoint_sha256}")
                entry = {"model": model, "names": names, "manifest": manifest, "config": config,
                         "target_class_ids": target_ids, "sha256": checkpoint_sha256,
                         "settings": settings,
                         "framework": "ultralytics",
                         "inference_lock": RLock()}
                self._models[role] = entry
                return entry
            except Exception as exc:
                detail = str(exc).replace(str(config.path), "<configured checkpoint>")
                self._errors[role] = detail
                raise ModelLoadError(f"Unable to load model role '{role}': {detail}") from exc

    def readiness(self):
        result = {}
        for role, config in self.configs.items():
            readiness_reason = None
            if role in self._models:
                state = "READY"
            elif config.framework == "mmdetection":
                if role != "panel_detection":
                    state = "MODEL_UNAVAILABLE"
                elif not config.inference_config or not config.inference_config.is_file():
                    state = "MODEL_UNAVAILABLE"
                elif not config.path.is_file():
                    state = "MODEL_UNAVAILABLE"
                    readiness_reason = "CHECKPOINT_UNAVAILABLE"
                else:
                    from .mmdetection_adapter import MMDetectionMaskRCNNAdapter
                    adapter_status = MMDetectionMaskRCNNAdapter(
                        config.inference_config, config.path, approved_root=config.path.parent
                    ).status()
                    state = adapter_status["status"]
                    readiness_reason = adapter_status.get("reason")
            else:
                state = "AVAILABLE" if config.path.is_file() else "MODEL_UNAVAILABLE"
            if role in self._errors:
                state = "MODEL_ERROR"
            loaded_manifest = self._models.get(role, {}).get("manifest", {})
            loaded_settings = self._models.get(role, {}).get("settings", {})
            result[role] = {"status": state, "configured": config.path.is_file(),
                            "framework": config.framework,
                            "capabilities": ({"role": role, "task": "instance_segmentation",
                                              "modalities": ["rgb"], "instance_masks": True}
                                             if role == "panel_detection" and config.framework == "mmdetection" else
                                             {"role": role, "task": config.task,
                                              "modalities": [config.modality],
                                              "instance_masks": config.task == "segment"}),
                            "reason": readiness_reason or ("MMDETECTION_RUNTIME_UNAVAILABLE" if config.framework == "mmdetection" and state == "ENVIRONMENT_UNAVAILABLE" else
                                       "CHECKPOINT_UNAVAILABLE" if config.framework == "mmdetection" and not config.path.is_file() else
                                       "MMDET_CONFIG_UNAVAILABLE" if config.framework == "mmdetection" and not (config.inference_config and config.inference_config.is_file()) else None),
                            "version": loaded_settings.get("version", loaded_manifest.get("version", config.version)),
                            "sha256": self._models.get(role, {}).get("sha256"),
                            "classes": {str(k): v for k, v in self._models.get(role, {}).get("names", {}).items()},
                            "settings": self._models.get(role, {}).get("settings"),
                            "error": self._errors.get(role)}
        return result

    def describe(self, role):
        """Return traceable deployment metadata when a model is loaded."""
        entry = self._models.get(role)
        config = self.configs[role]
        if not entry:
            ready = self.readiness()[role]
            return {"model_id": role, "role": role, "status": ready["status"],
                    "framework": config.framework, "reason": ready.get("reason")}
        manifest = entry["manifest"]
        settings = entry["settings"]
        return {"model_id": manifest.get("model_id", role), "role": role,
                "framework": entry.get("framework", config.framework),
                "architecture": manifest.get("architecture"), "version": settings["version"],
                "sha256": entry["sha256"],
                "class_names": {str(k): v for k, v in entry["names"].items()}, "image_size": settings["image_size"],
                "confidence_threshold": settings["confidence"], "nms_threshold": settings["nms_iou"],
                "task": settings["task"], "preprocessing": {**(manifest.get("preprocessing") or {}),
                    "color_space": settings["color_space"], "normalization": settings["normalization"]},
                "device": config.device,
                "training_dataset_version": manifest.get("training_dataset_version"),
                "evaluation_metrics": manifest.get("evaluation_metrics")}

    def unload(self):
        with self._lock:
            for entry in self._models.values():
                close = getattr(entry.get("model"), "close", None)
                if callable(close):
                    close()
            self._models.clear()
            self._errors.clear()


registry = ModelRegistry()
