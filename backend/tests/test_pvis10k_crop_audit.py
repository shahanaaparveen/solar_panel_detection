import json

from PIL import Image
from pycocotools import mask as mask_utils

from backend.training.audit_pvis10k_crops import audit_crops


def _make_dataset(tmp_path, *, duplicate_ids=False, unlisted_file=False):
    source_images = tmp_path / "source" / "images"
    crop_images = tmp_path / "crops" / "images"
    source_images.mkdir(parents=True)
    crop_images.mkdir(parents=True)
    source_image = Image.new("RGB", (10, 10), (30, 80, 120))
    source_image.save(source_images / "original.jpg")
    source_image.save(crop_images / "tile.jpg")

    polygon = [1, 1, 8, 1, 8, 8, 1, 8]
    rle = mask_utils.merge(mask_utils.frPyObjects([polygon], 10, 10))
    annotation = {
        "id": 201, "image_id": 101, "source_image_id": 1,
        "source_annotation_id": 11, "category_id": 1,
        "segmentation": [polygon], "area": float(mask_utils.area(rle)),
        "bbox": mask_utils.toBbox(rle).astype(float).tolist(), "iscrowd": 0,
    }
    crop_image = {
        "id": 101, "file_name": "tile.jpg", "width": 10, "height": 10,
        "source_image_id": 1, "source_file_name": "original.jpg",
        "x_offset": 0, "y_offset": 0,
    }
    source_coco = {
        "images": [{"id": 1, "file_name": "original.jpg", "width": 10, "height": 10}],
        "annotations": [{**annotation, "id": 11, "image_id": 1,
                          "source_annotation_id": None, "source_image_id": 1}],
        "categories": [{"id": 1, "name": "pv_panel"}],
    }
    crop_images_rows = [crop_image, dict(crop_image)] if duplicate_ids else [crop_image]
    crop_annotations = [annotation, dict(annotation)] if duplicate_ids else [annotation]
    if unlisted_file:
        Image.new("RGB", (10, 10), (0, 0, 0)).save(crop_images / "unlisted.jpg")
    crop_coco = {
        "images": crop_images_rows, "annotations": crop_annotations,
        "categories": [{"id": 1, "name": "pv_panel"}],
    }
    source_path = tmp_path / "source" / "instances.json"
    crop_path = tmp_path / "crops" / "instances.json"
    source_path.write_text(json.dumps(source_coco), encoding="utf-8")
    crop_path.write_text(json.dumps(crop_coco), encoding="utf-8")
    return source_path, source_images, crop_path, crop_images


def test_crop_audit_passes_geometry_lineage_and_file_inventory(tmp_path):
    source, source_images, crops, crop_images = _make_dataset(tmp_path)

    report = audit_crops(source, source_images, crops, crop_images)

    assert report["issue_count"] == 0
    assert report["source_annotations_emitted_at_least_once"] == 1
    assert report["max_polygon_symmetric_difference_area"] == 0
    assert report["duplicate_crop_image_id_count"] == 0
    assert report["duplicate_crop_annotation_id_count"] == 0
    assert report["missing_crop_image_file_count"] == 0
    assert report["unlisted_crop_image_file_count"] == 0


def test_crop_audit_reports_duplicate_ids_and_unlisted_tiles(tmp_path):
    source, source_images, crops, crop_images = _make_dataset(
        tmp_path, duplicate_ids=True, unlisted_file=True)

    report = audit_crops(source, source_images, crops, crop_images)

    assert report["duplicate_crop_image_id_count"] == 1
    assert report["duplicate_crop_annotation_id_count"] == 1
    assert report["duplicate_crop_file_name_count"] == 1
    assert report["unlisted_crop_image_file_count"] == 1
    assert report["issue_count"] >= 4


def test_crop_audit_checks_crowd_identity_and_positive_raster_geometry(tmp_path):
    source, source_images, crops, crop_images = _make_dataset(tmp_path)
    data = json.loads(crops.read_text(encoding="utf-8"))
    data["annotations"][0]["iscrowd"] = 1
    crops.write_text(json.dumps(data), encoding="utf-8")

    report = audit_crops(source, source_images, crops, crop_images)

    assert any(issue["issue"] == "iscrowd_lineage_mismatch" for issue in report["issues"])
