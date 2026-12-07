import numpy as np
import pytest

from backend.training.polygon_pipeline import (
    deduplicate_overlapping_tile_instances,
    geometry_fingerprint,
    mask_prediction_to_geometry,
    mask_to_polygon_components,
)
from backend.vision.inference.mask_storage import load_instance_mask, store_instance_mask
from backend.vision.inference.segmentation_geometry import tile_mask_to_image_geometry
from backend.vision.mapping.segmentation_adapter import map_segmentation_predictions
from backend.vision.mapping.panel_postprocessing import postprocess_panel_detections
from backend.vision.schemas.panel_geometry import (
    COORDINATE_SPACE, GEOMETRY_VERSION, InstancePrediction,
    coco_xywh_to_xyxy, normalize_instance_geometry,
    normalized_yolo_xywh_to_xyxy, xyxy_to_coco_xywh,
    xyxy_to_normalized_yolo_xywh,
)


def _geom(width=100, height=80):
    return {
        "geometry_type": "MultiPolygon", "geometry_version": GEOMETRY_VERSION,
        "coordinate_space": COORDINATE_SPACE, "image_width": width,
        "image_height": height,
        "polygons": [
            {"exterior": [[10, 10], [30, 10], [30, 20], [10, 20]], "holes": []},
            {"exterior": [[40, 10], [60, 10], [60, 20], [40, 20]],
             "holes": [[[45, 12], [45, 16], [50, 16], [50, 12]]]},
        ],
        "bbox_xyxy": [10, 10, 60, 20], "mask_reference": None,
    }


def test_legacy_ring_and_canonical_components_are_migration_free():
    legacy = [[1, 1], [8, 1], [8, 5], [1, 5]]
    normalized_legacy = normalize_instance_geometry(legacy, image_width=10, image_height=8)
    assert normalized_legacy["geometry_type"] == "Polygon"
    assert normalized_legacy["polygons"][0]["exterior"] == legacy
    multi = normalize_instance_geometry(_geom())
    assert multi["geometry_type"] == "MultiPolygon"
    assert len(multi["polygons"]) == 2
    assert len(multi["polygons"][1]["holes"]) == 1


def test_invalid_coordinate_system_bounds_and_bbox_are_rejected():
    geom = _geom()
    geom["coordinate_space"] = "normalized_yolo"
    with pytest.raises(ValueError, match="coordinate_space"):
        normalize_instance_geometry(geom)
    geom = _geom()
    geom["bbox_xyxy"] = [0, 0, 1, 1]
    with pytest.raises(ValueError, match="bbox_xyxy"):
        normalize_instance_geometry(geom)
    with pytest.raises(ValueError, match="outside"):
        normalize_instance_geometry([[0, 0], [101, 0], [0, 10]], image_width=100, image_height=80)


def test_explicit_bbox_coordinate_adapters_round_trip_without_inference():
    xyxy = coco_xywh_to_xyxy([10, 20, 30, 40])
    assert xyxy == [10, 20, 40, 60]
    assert xyxy_to_coco_xywh(xyxy) == [10, 20, 30, 40]
    yolo = xyxy_to_normalized_yolo_xywh(xyxy, image_width=100, image_height=100)
    assert yolo == [0.25, 0.4, 0.3, 0.4]
    assert normalized_yolo_xywh_to_xyxy(yolo, image_width=100, image_height=100) == pytest.approx(xyxy)
    with pytest.raises(ValueError, match="Normalized YOLO"):
        normalized_yolo_xywh_to_xyxy([1.2, 0.5, 0.2, 0.2], image_width=100, image_height=100)


def test_prediction_contract_validates_identity_and_geometry_bounds(tmp_path):
    mask_ref = store_instance_mask(
        np.zeros((80, 100), dtype=np.uint8), root=tmp_path, model_id="panel-seg",
        model_version="v1", source_image_id="img-1", geometry_version=GEOMETRY_VERSION,
    )
    geometry = _geom()
    geometry["mask_reference"] = mask_ref
    prediction = InstancePrediction(
        instance_id="inst-1", class_id=0, class_name="solar_panel", confidence=0.91,
        bbox_xyxy=(10, 10, 60, 20), image_width=100, image_height=80,
        model_id="panel-seg", model_version="v1", source_image_id="img-1",
        inspection_id="inspection-1", job_id="job-1", geometry=geometry,
        inference_metadata={"latency_ms": 2.4}, project_id="project-1",
        model_framework="mmdetection", checkpoint_sha256="b" * 64,
        inference_timestamp="2026-12-04T00:00:00+00:00",
        prediction_provenance={"model_run_id": "run-1"},
    ).to_dict()
    assert prediction["geometry_v2"]["geometry_type"] == "MultiPolygon"
    assert prediction["mask"] == geometry["polygons"][0]["exterior"]
    assert prediction["coordinate_convention"] == "xyxy_pixels_exif_oriented"
    assert prediction["detection_id"] == "inst-1"
    assert prediction["project_id"] == "project-1"
    assert prediction["model_framework"] == "mmdetection"
    assert prediction["checkpoint_sha256"] == "b" * 64
    assert prediction["coordinate_space"] == COORDINATE_SPACE
    assert len(prediction["polygons"]) == 2
    geometry["mask_reference"] = {**mask_ref, "source_image_id": "other-image"}
    with pytest.raises(ValueError, match="provenance"):
        InstancePrediction(
            instance_id="inst-1", class_id=0, class_name="solar_panel", confidence=0.91,
            bbox_xyxy=(10, 10, 60, 20), image_width=100, image_height=80,
            model_id="panel-seg", model_version="v1", source_image_id="img-1",
            inspection_id="inspection-1", job_id="job-1", geometry=geometry,
            inference_metadata={},
        ).to_dict()


def test_mapping_adapter_preserves_geometry_identity_and_job_scope():
    prediction = InstancePrediction(
        instance_id="inst-1", class_id=0, class_name="solar_panel", confidence=0.99,
        bbox_xyxy=(10, 10, 60, 20), image_width=100, image_height=80,
        model_id="synthetic-contract-fixture", model_version="fixture-v1",
        source_image_id="img-1", inspection_id="inspection-1", job_id="job-1",
        geometry=_geom(), inference_metadata={},
    ).to_dict()
    mapped = map_segmentation_predictions(
        [prediction], image_width=100, image_height=80, image_id="img-1",
        inspection_id="inspection-1", job_id="job-1", target_class_ids={0},
    )
    assert len(mapped["panels"]) == 1
    panel = mapped["panels"][0]
    assert panel["geometry"] == _geom()["polygons"][0]["exterior"]
    assert len(panel["geometry_v2"]["polygons"]) == 2
    assert panel["instance_id"] == "inst-1"
    assert panel["inspection_id"] == "inspection-1"
    assert panel["job_id"] == "job-1"
    with pytest.raises(ValueError, match="inspection/job"):
        map_segmentation_predictions(
            [prediction], image_width=100, image_height=80, image_id="img-1",
            inspection_id="inspection-2", job_id="job-1", target_class_ids={0},
        )


def test_mask_aware_duplicate_filter_keeps_separate_panels_with_overlapping_boxes():
    def geometry(x1, y1, x2, y2):
        return {
            "geometry_type": "Polygon", "geometry_version": GEOMETRY_VERSION,
            "coordinate_space": COORDINATE_SPACE, "image_width": 100, "image_height": 100,
            "polygons": [{"exterior": [[x1, y1], [x2, y1], [x2, y2], [x1, y2]], "holes": []}],
            "bbox_xyxy": [x1, y1, x2, y2], "mask_reference": None,
        }
    detections = [
        {"class_id": 0, "class_name": "solar_panel", "confidence": 0.95,
         "bbox": {"x1": 10, "y1": 10, "x2": 40, "y2": 40}, "geometry_v2": geometry(15, 15, 25, 25)},
        {"class_id": 0, "class_name": "solar_panel", "confidence": 0.90,
         "bbox": {"x1": 12, "y1": 12, "x2": 42, "y2": 42}, "geometry_v2": geometry(30, 30, 40, 40)},
    ]
    result = postprocess_panel_detections(
        {"image_id": "img", "image_width": 100, "image_height": 100, "detections": detections},
        min_confidence=0.1, iou_threshold=0.5,
    )
    assert len(result["panels"]) == 2
    detections[1]["geometry_v2"] = geometry(15, 15, 25, 25)
    duplicate_result = postprocess_panel_detections(
        {"image_id": "img", "image_width": 100, "image_height": 100, "detections": detections},
        min_confidence=0.1, iou_threshold=0.5,
    )
    assert len(duplicate_result["panels"]) == 1


def test_mask_storage_round_trip_is_external_content_addressed_and_verified(tmp_path):
    mask = np.zeros((20, 30), dtype=np.uint8)
    mask[3:12, 4:16] = 1
    ref = store_instance_mask(mask, root=tmp_path, model_id="m", model_version="v1",
                              source_image_id="img", geometry_version=GEOMETRY_VERSION)
    assert ref["width"] == 30 and ref["height"] == 20
    assert ref["encoding"] == "npz-zlib-uint8-binary-v1"
    assert np.array_equal(load_instance_mask(ref, root=tmp_path), mask)
    path = tmp_path / ref["path"]
    path.write_bytes(path.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="checksum"):
        load_instance_mask(ref, root=tmp_path)


def test_mask_to_polygons_preserves_components_and_holes():
    mask = np.zeros((40, 60), dtype=np.uint8)
    mask[4:20, 5:22] = 1
    mask[9:14, 10:16] = 0
    mask[25:34, 38:54] = 1
    components = mask_to_polygon_components(mask)
    assert len(components) == 2
    assert sum(len(poly["holes"]) for poly in components) == 1
    geometry = mask_prediction_to_geometry(mask, tile_bounds=(0, 0, 60, 40), image_size=(60, 40))
    assert geometry["geometry_type"] == "MultiPolygon"
    assert geometry["bbox_xyxy"] == [5.0, 4.0, 54.0, 34.0]


def test_production_mask_adapter_keeps_components_and_applies_tile_offset_once():
    mask = np.zeros((20, 20), dtype=np.uint8)
    mask[2:12, 2:9] = 1
    mask[5:8, 4:7] = 0
    mask[4:15, 13:18] = 1
    geometry = tile_mask_to_image_geometry(
        mask, tile_origin=(5, 4), tile_size=(20, 20), image_size=(40, 30)
    )
    assert geometry["geometry_type"] == "MultiPolygon"
    assert len(geometry["polygons"]) == 2
    assert sum(bool(polygon["holes"]) for polygon in geometry["polygons"]) == 1
    assert geometry["bbox_xyxy"] == [7.0, 6.0, 23.0, 19.0]
    assert geometry["transform_history"][0]["tile_origin_xy"] == [5, 4]
    with pytest.raises(ValueError, match="exactly match"):
        tile_mask_to_image_geometry(mask, tile_origin=(0, 0), tile_size=(10, 10), image_size=(40, 30))


def test_tile_mask_is_lifted_once_and_duplicate_suppression_is_job_scoped():
    local = np.ones((12, 12), dtype=np.uint8)
    a = mask_prediction_to_geometry(local, tile_bounds=(0, 0, 12, 12), image_size=(20, 20))
    b = mask_prediction_to_geometry(local, tile_bounds=(4, 4, 16, 16), image_size=(20, 20))
    assert a["bbox_xyxy"] == [0.0, 0.0, 12.0, 12.0]
    assert b["bbox_xyxy"] == [4.0, 4.0, 16.0, 16.0]
    full_a = np.zeros((20, 20), dtype=np.uint8); full_a[:12, :12] = 1
    full_b = np.zeros((20, 20), dtype=np.uint8); full_b[4:16, 4:16] = 1
    rows = [
        {"class_id": 0, "confidence": 0.8, "image_id": "img", "job_id": "job", "mask_array": full_a},
        {"class_id": 0, "confidence": 0.9, "image_id": "img", "job_id": "job", "mask_array": full_b},
        {"class_id": 0, "confidence": 0.7, "image_id": "img", "job_id": "other-job", "mask_array": full_a},
    ]
    kept = deduplicate_overlapping_tile_instances(rows, mask_iou_threshold=0.25)
    assert len(kept) == 2
    assert kept[0]["job_id"] == "job" and kept[0]["confidence"] == 0.9
    assert kept[1]["job_id"] == "other-job"


def test_geometry_fingerprint_ignores_ring_start_and_winding():
    geom_a = normalize_instance_geometry({**_geom(), "polygons": [_geom()["polygons"][0]],
                                          "geometry_type": "Polygon", "bbox_xyxy": [10, 10, 30, 20]})
    ring = list(reversed(_geom()["polygons"][0]["exterior"][1:] + _geom()["polygons"][0]["exterior"][:1]))
    geom_b = normalize_instance_geometry({**_geom(), "polygons": [{"exterior": ring, "holes": []}],
                                          "geometry_type": "Polygon", "bbox_xyxy": [10, 10, 30, 20]})
    assert geometry_fingerprint(geom_a) == geometry_fingerprint(geom_b)
