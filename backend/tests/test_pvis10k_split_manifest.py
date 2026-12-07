import json

import pytest

from backend.training.build_pvis10k_split_manifest import (
    FIT_STATIONS,
    TRAIN_STATIONS,
    VALIDATION_STATIONS,
    build_manifest,
)


def _make_train_tree(root):
    for station in TRAIN_STATIONS:
        station_root = root / station
        images = station_root / "images"
        images.mkdir(parents=True)
        (images / "image.jpg").write_bytes(b"test-image-placeholder")
        (station_root / "instances.json").write_text(json.dumps({
            "images": [{"id": 1, "file_name": "nested/image.jpg", "width": 20, "height": 10}],
            "annotations": [{"id": 2, "image_id": 1}, {"id": 3, "image_id": 1}],
        }), encoding="utf-8")


def test_split_manifest_records_every_train_image_and_station_assignment(tmp_path):
    source = tmp_path / "train"
    source.mkdir()
    _make_train_tree(source)
    jsonl = tmp_path / "out" / "split.jsonl"
    summary_path = tmp_path / "out" / "summary.json"

    summary = build_manifest(source, jsonl, summary_path)

    records = [json.loads(line) for line in jsonl.read_text().splitlines()]
    assert len(records) == len(TRAIN_STATIONS)
    assert summary["record_count"] == len(TRAIN_STATIONS)
    assert {r["source_station"] for r in records if r["development_assignment"] == "development_fit"} == set(FIT_STATIONS)
    assert {r["source_station"] for r in records if r["development_assignment"] == "development_validation"} == set(VALIDATION_STATIONS)
    assert all(r["final_twelve_station_fit_member"] for r in records)
    assert all(r["source_annotation_count"] == 2 for r in records)


def test_split_manifest_refuses_to_overwrite(tmp_path):
    source = tmp_path / "train"
    source.mkdir()
    _make_train_tree(source)
    jsonl = tmp_path / "split.jsonl"
    summary_path = tmp_path / "summary.json"
    build_manifest(source, jsonl, summary_path)

    with pytest.raises(FileExistsError):
        build_manifest(source, jsonl, summary_path)
