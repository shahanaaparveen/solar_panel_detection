import hashlib
import importlib.util
import json
import sys
import types
from pathlib import Path
from types import SimpleNamespace


SCRIPT = Path(__file__).parents[1] / "training" / "linux_cuda" / "scripts" / "prepare_official_config.py"
STATIONS = ("009", "010", "012", "016", "017", "018", "019", "020", "021", "029", "033", "034")


def test_derived_config_rewrites_all_roots_disables_evaluation_and_pins_weights(tmp_path, monkeypatch):
    datasets = [SimpleNamespace(type="CocoDataset",
                                data_root="./data/",
                                ann_file=f"train-crop/{station}/instances.json",
                                data_prefix=SimpleNamespace(img=f"train-crop/{station}/images"))
                for station in STATIONS]
    config = SimpleNamespace(
        train_dataloader=SimpleNamespace(dataset=SimpleNamespace(type="ConcatDataset", datasets=datasets)),
        model=SimpleNamespace(backbone=SimpleNamespace(init_cfg=SimpleNamespace(checkpoint="torchvision://resnet50"))),
        dump=lambda output: Path(output).write_text("derived config", encoding="utf-8"),
    )

    class FakeConfig:
        @staticmethod
        def fromfile(_path):
            return config

    mmengine_module = types.ModuleType("mmengine")
    config_module = types.ModuleType("mmengine.config")
    config_module.Config = FakeConfig
    mmengine_module.config = config_module
    monkeypatch.setitem(sys.modules, "mmengine", mmengine_module)
    monkeypatch.setitem(sys.modules, "mmengine.config", config_module)

    spec = importlib.util.spec_from_file_location("prepare_official_config_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    official_config = tmp_path / "official.py"
    official_config.write_text("# pinned fixture", encoding="utf-8")
    data_root = tmp_path / "data"
    for station in STATIONS:
        station_root = data_root / "train-crop" / station
        (station_root / "images").mkdir(parents=True)
        (station_root / "instances.json").write_text("{}", encoding="utf-8")
    weights = tmp_path / "resnet50.pth"
    weights.write_bytes(b"test initialization fixture")
    expected_weights_hash = hashlib.sha256(weights.read_bytes()).hexdigest()
    monkeypatch.setattr(module, "INITIALIZATION_SHA256", expected_weights_hash)
    output_config = tmp_path / "output" / "derived.py"

    result = module.prepare(official_config, data_root, output_config, weights)

    assert result["training_stations"] == list(STATIONS)
    assert all(dataset.data_root == str(data_root.resolve()) + "/" for dataset in datasets)
    assert config.model.backbone.init_cfg.checkpoint == str(weights.resolve())
    assert config.val_dataloader is None and config.test_dataloader is None
    assert result["sealed_test_data_access"] is False
    assert result["initialization_checkpoint_sha256"] == expected_weights_hash
    assert output_config.is_file()
