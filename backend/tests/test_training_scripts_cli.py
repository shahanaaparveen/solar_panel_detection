"""Unit tests for GPU/accuracy upgrades in training and evaluation scripts."""
import json
import sys
import types
from types import SimpleNamespace

from backend.training import evaluate_pvis10k, prepare_pvis10k, train_common


def test_evaluate_resolve_device_explicit_and_auto(monkeypatch):
    assert evaluate_pvis10k._resolve_device("cpu") == "cpu"
    assert evaluate_pvis10k._resolve_device("0") == "0"
    monkeypatch.setattr("torch.cuda.is_available", lambda: True)
    assert evaluate_pvis10k._resolve_device("auto") == "0"
    monkeypatch.setattr("torch.cuda.is_available", lambda: False)
    assert evaluate_pvis10k._resolve_device("auto") == "cpu"


def test_prepare_pvis10k_full_train_subsets_are_disjoint():
    full = prepare_pvis10k.FULL_TRAIN_SUBSETS
    assert len(full["train"]) == 11
    assert full["val"] == ("PVDataset_train_033.zip",)
    assert full["test"] == ("PVDataset_test_024.zip",)
    assert set(full["train"]).isdisjoint(set(full["val"]))
    assert set(full["train"]).isdisjoint(set(full["test"]))


def test_train_common_passes_gpu_and_dense_panel_args(tmp_path, monkeypatch):
    data_yaml = tmp_path / "data.yaml"
    data_yaml.write_text("train: images/train\nval: images/val\nnames:\n  0: pv_panel\n", encoding="utf-8")
    split_manifest = tmp_path / "split.json"
    split_manifest.write_text(json.dumps({
        "dataset_version": "test-v1",
        "splits": {
            "train": [{"image": "a.jpg", "group_id": "s1"}],
            "val": [{"image": "b.jpg", "group_id": "s2"}],
            "test": [{"image": "c.jpg", "group_id": "s3"}],
        },
    }), encoding="utf-8")

    captured = {}

    class FakeYOLO:
        def __init__(self, pretrained):
            captured["pretrained"] = pretrained
            self.trainer = SimpleNamespace(save_dir=tmp_path / "runs" / "panel_detection")

        def train(self, **kwargs):
            captured["train_kwargs"] = kwargs
            return SimpleNamespace(results_dict={"metrics/mAP50(B)": 0.85})

    fake_ultralytics = types.ModuleType("ultralytics")
    fake_ultralytics.YOLO = FakeYOLO
    fake_ultralytics.__version__ = "8.4.0-test"
    monkeypatch.setitem(sys.modules, "ultralytics", fake_ultralytics)

    train_common.run_training(
        "panel_detection",
        "test",
        [
            "--data", str(data_yaml),
            "--split-manifest", str(split_manifest),
            "--pretrained", "yolo11s.pt",
            "--imgsz", "512",
            "--batch", "16",
            "--epochs", "30",
            "--max-det", "1500",
            "--device", "0",
            "--project", str(tmp_path / "runs"),
        ],
    )

    kwargs = captured["train_kwargs"]
    assert kwargs["amp"] is True
    assert kwargs["cos_lr"] is True
    assert kwargs["close_mosaic"] == 10
    assert kwargs["max_det"] == 1500
    assert kwargs["device"] == "0"
    assert kwargs["task"] == "detect"
    saved = json.loads((tmp_path / "runs" / "panel_detection" / "solar_inspect_training_run.json").read_text(encoding="utf-8"))
    assert saved["parameters"]["max_det"] == 1500
    assert saved["parameters"]["amp"] is True
    assert saved["parameters"]["cos_lr"] is True
