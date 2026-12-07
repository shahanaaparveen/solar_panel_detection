import json

from PIL import Image

from backend.training.audit_pvis10k_images import audit


def _station(root, station, image_name="same.jpg", width=32, coco_width=None):
    station_root = root / "train" / station
    images = station_root / "images"
    images.mkdir(parents=True)
    Image.new("RGB", (width, 24), (60, 120, 180)).save(images / image_name)
    (station_root / "instances.json").write_text(json.dumps({
        "images": [{"id": 1, "file_name": image_name,
                    "width": coco_width if coco_width is not None else width, "height": 24}],
        "annotations": [],
    }), encoding="utf-8")


def test_image_audit_decodes_hashes_and_reports_exact_cross_station_duplicates(tmp_path):
    _station(tmp_path, "001")
    _station(tmp_path, "002")

    report = audit(tmp_path, ["001", "002"], near_distance=4)

    assert report["image_count"] == 2
    assert report["issue_count"] == 0
    assert report["exact_duplicate_group_count"] == 1
    assert {row["station_id"] for row in report["exact_duplicate_groups"][0]} == {"001", "002"}


def test_image_audit_reports_coco_dimension_mismatch(tmp_path):
    _station(tmp_path, "001", width=32, coco_width=31)

    report = audit(tmp_path, ["001"], near_distance=4)

    assert report["image_count"] == 1
    assert report["issue_count"] == 1
    assert report["issues"][0]["issue"] == "coco_dimensions_mismatch"
