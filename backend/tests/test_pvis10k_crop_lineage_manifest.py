import hashlib
import json
import pytest

from PIL import Image

from backend.training.build_pvis10k_crop_lineage_manifest import build_manifest


STATIONS = ("009", "010", "012", "016", "017", "018", "019", "020", "021", "029", "033", "034")


def test_manifest_records_hashes_and_station_level_splits(tmp_path):
    source_root = tmp_path / "source"
    crop_root = tmp_path / "crop"
    image_rows = []

    for station in STATIONS:
        source_station = source_root / "train" / station
        crop_station = crop_root / "train-crop" / station
        source_images = source_station / "images"
        crop_images = crop_station / "images"
        source_images.mkdir(parents=True)
        crop_images.mkdir(parents=True)
        source_path = source_images / "source.jpg"
        crop_path = crop_images / f"{station}_0000_0000.jpg"
        Image.new("RGB", (8, 8), (20, 40, 60)).save(source_path)
        Image.new("RGB", (8, 8), (60, 40, 20)).save(crop_path)
        source_sha = hashlib.sha256(source_path.read_bytes()).hexdigest()

        source_coco = {
            "images": [{"id": 1, "file_name": "source.jpg", "width": 8, "height": 8}],
            "annotations": [{"id": 21, "image_id": 1, "category_id": 1,
                             "bbox": [0, 0, 8, 8]}],
            "categories": [{"id": 1, "name": "pv_panel"}],
        }
        crop_coco = {
            "images": [{"id": 101, "file_name": crop_path.name, "width": 8, "height": 8,
                        "source_image_id": 1, "source_file_name": "source.jpg",
                        "x_offset": 0, "y_offset": 0}],
            "annotations": [{"id": 201, "image_id": 101, "source_image_id": 1,
                             "source_annotation_id": 21, "category_id": 1,
                             "area": 64, "bbox": [0, 0, 8, 8]}],
            "categories": [{"id": 1, "name": "pv_panel"}],
        }
        (source_station / "instances.json").write_text(json.dumps(source_coco), encoding="utf-8")
        (crop_station / "instances.json").write_text(json.dumps(crop_coco), encoding="utf-8")
        (crop_station / "instances.report.json").write_text(
            json.dumps({"counts": {"expected_patches": 1, "kept": 1}}), encoding="utf-8")
        crop_audit_root = tmp_path / "crop_audits"
        crop_audit_root.mkdir(exist_ok=True)
        (crop_audit_root / f"phase8_crop_geometry_audit_station_{station}.json").write_text(
            json.dumps({
                "issue_count": 0,
                "source_coco": str(source_station / "instances.json"),
                "crop_coco": str(crop_station / "instances.json"),
                "source_annotations": 1,
                "crop_annotations": 1,
                "source_annotations_with_no_retained_crop": [],
            }),
            encoding="utf-8")
        image_rows.append({"station_id": station, "image_id": 1, "sha256": source_sha})

    image_audit = tmp_path / "image_audit.json"
    image_audit.write_text(json.dumps({"images": image_rows}), encoding="utf-8")
    split = tmp_path / "split.md"
    split.write_text("test split definition", encoding="utf-8")
    manifest = tmp_path / "manifest.jsonl"

    summary = build_manifest(source_root, crop_root, image_audit, split, crop_audit_root, manifest)

    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    assert summary["station_count"] == 12
    assert summary["crop_image_count"] == 12
    assert summary["crop_annotation_count"] == 12
    assert summary["global_filename_collision_count"] == 0
    assert {row["station_id"]: row["development_split"] for row in rows}["009"] == "development_fit"
    assert {row["station_id"]: row["development_split"] for row in rows}["018"] == "development_fit"
    assert {row["station_id"]: row["development_split"] for row in rows}["033"] == "development_validation"
    assert {row["station_id"]: row["development_split"] for row in rows}["010"] == "development_excluded"
    assert rows[0]["source_image"]["sha256"] == image_rows[0]["sha256"]
    assert len(rows[0]["crop_image"]["sha256"]) == 64
    assert rows[0]["crop_annotation_ids"] == [201]
    assert rows[0]["annotation_lineage"] == [{
        "crop_annotation_id": 201,
        "source_annotation_id": 21,
        "category_id": 1,
        "retention_status": "retained_bbox_within_crop",
        "source_geometry_ref": {
            "source_coco_sha256": rows[0]["source_image"]["source_coco_sha256"],
            "source_annotation_id": 21,
        },
        "crop_geometry_ref": {
            "crop_coco_sha256": rows[0]["crop_image"]["crop_coco_sha256"],
            "crop_annotation_id": 201,
        },
    }]
    assert rows[0]["preprocessing_version"] == "pvis10k-official-crop-512-stride-448-v1"
    assert summary["crop_annotation_class_counts"] == {"1": 12}
    assert summary["crop_mask_area_bins"] == {"small_le_32px_square": 12}
    assert summary["stations"]["009"]["crop_output_bytes"] > 0


def test_manifest_refuses_a_nonpassing_station_audit(tmp_path):
    source_root = tmp_path / "source"
    crop_root = tmp_path / "crop"
    crop_audit_root = tmp_path / "crop_audits"
    crop_audit_root.mkdir()
    for station in STATIONS:
        audit_path = crop_audit_root / f"phase8_crop_geometry_audit_station_{station}.json"
        audit_path.write_text(json.dumps({"issue_count": 1}), encoding="utf-8")
    image_audit = tmp_path / "image_audit.json"
    image_audit.write_text(json.dumps({"images": []}), encoding="utf-8")
    split = tmp_path / "split.md"
    split.write_text("split", encoding="utf-8")

    with pytest.raises(ValueError, match="not passing"):
        build_manifest(source_root, crop_root, image_audit, split, crop_audit_root,
                       tmp_path / "manifest.jsonl")
