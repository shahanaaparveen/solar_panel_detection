import hashlib
import json
import zipfile

from backend.training.audit_pvis10k_annotations import audit_archive


def _archive(tmp_path, coco):
    path = tmp_path / "PVDataset_train_009.zip"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("train/009/instances.json", json.dumps(coco))
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return path, digest


def _coco():
    return {
        "categories": [{"id": 1, "name": "pv_panel"}],
        "images": [{"id": 1, "file_name": "tile.jpg", "width": 10, "height": 10}],
        "annotations": [{
            "id": 7, "image_id": 1, "category_id": 1,
            "segmentation": [[1, 1, 8, 1, 8, 8, 1, 8]],
            "bbox": [1, 1, 7, 7], "area": 49, "iscrowd": 0,
        }],
    }


def test_annotation_archive_audit_accepts_valid_polygon_coco(tmp_path):
    path, digest = _archive(tmp_path, _coco())

    report = audit_archive(path, digest)

    assert report["image_count"] == 1
    assert report["annotation_count"] == 1
    assert report["malformed_annotation_count"] == 0


def test_annotation_archive_audit_reports_unknown_image_reference(tmp_path):
    coco = _coco()
    coco["annotations"][0]["image_id"] = 404
    path, digest = _archive(tmp_path, coco)

    report = audit_archive(path, digest)

    assert report["malformed_annotation_count"] == 1
    assert report["malformed_examples"][0]["error"] == "unknown image_id"
