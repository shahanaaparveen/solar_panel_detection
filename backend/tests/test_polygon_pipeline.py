import math

import numpy as np
import pytest

from backend.training.polygon_pipeline import (
    binary_mask_bbox,
    clip_fragments_to_rect,
    clip_geometry_polygons_to_rect,
    coco_polygons_to_tile,
    flatten_coco_polygons,
    mask_iou,
    parse_coco_polygons,
    paste_tile_mask,
    polygon_bounds_xywh,
    rasterize_coco_instance,
    image_geometry_to_tile,
    tile_geometry_to_image,
    tile_polygons_to_coco,
)


def test_multiple_fragments_stay_one_annotation_and_keep_bounds():
    segmentation = [
        [1, 1, 5, 1, 5, 5, 1, 5],
        [10, 2, 13, 2, 13, 6, 10, 6],
    ]
    fragments = parse_coco_polygons(segmentation)
    assert len(fragments) == 2
    assert polygon_bounds_xywh(fragments) == [1, 1, 12, 5]
    assert flatten_coco_polygons(fragments) == segmentation


@pytest.mark.parametrize("bad", [None, {}, [], [[0, 0, 1, 1]], [[0, 0, 1, 1, 2]],
                                  [[0, 0, 1, 0, 2, 0]], [[0, 0, math.nan, 1, 2, 2]]])
def test_invalid_polygon_geometry_is_rejected(bad):
    with pytest.raises(ValueError):
        parse_coco_polygons(bad)


def test_clipping_preserves_image_edge_and_discards_outside_fragments():
    fragments = parse_coco_polygons([
        [-2, 1, 4, 1, 4, 5, -2, 5],
        [20, 20, 24, 20, 24, 24, 20, 24],
    ])
    clipped = clip_fragments_to_rect(fragments, (0, 0, 10, 10))
    assert len(clipped) == 1
    assert min(x for x, _ in clipped[0]) == 0
    assert max(x for x, _ in clipped[0]) == 4


def test_tile_clip_local_transform_and_inverse_round_trip():
    # One panel straddles the x=8 seam. Each tile gets only its visible piece.
    source = [[6, 2, 10, 2, 10, 6, 6, 6]]
    left = coco_polygons_to_tile(source, tile_bounds=(0, 0, 8, 8), image_size=(16, 8))
    right = coco_polygons_to_tile(source, tile_bounds=(8, 0, 16, 8), image_size=(16, 8))
    assert len(left) == len(right) == 1
    assert max(x for x, _ in left[0]) == 8
    assert min(x for x, _ in right[0]) == 0
    restored_left = tile_polygons_to_coco(left, tile_origin=(0, 0), tile_size=(8, 8), image_size=(16, 8))
    restored_right = tile_polygons_to_coco(right, tile_origin=(8, 0), tile_size=(8, 8), image_size=(16, 8))
    assert set(restored_left[0]) == {(6.0, 2.0), (8.0, 2.0), (8.0, 6.0), (6.0, 6.0)}
    assert set(restored_right[0]) == {(8.0, 2.0), (10.0, 2.0), (10.0, 6.0), (8.0, 6.0)}


def test_mask_bbox_reconstruction_and_iou_coordinate_frame():
    local = np.zeros((4, 5), dtype=np.uint8)
    local[1:4, 2:5] = 1
    full = paste_tile_mask(local, tile_bounds=(7, 3, 12, 7), image_size=(16, 10))
    assert binary_mask_bbox(full) == [9, 4, 12, 7]
    assert mask_iou(full, full.copy()) == 1.0
    shifted = paste_tile_mask(local, tile_bounds=(8, 3, 13, 7), image_size=(16, 10))
    assert 0 < mask_iou(full, shifted) < 1


def test_coco_mask_rasterization_unions_fragments_without_merging_instances():
    pytest.importorskip("pycocotools")
    mask = rasterize_coco_instance(
        [[1, 1, 5, 1, 5, 5, 1, 5], [10, 2, 13, 2, 13, 6, 10, 6]],
        width=16, height=8,
    )
    assert mask.shape == (8, 16)
    assert mask.dtype == np.uint8
    assert mask.sum() > 0
    assert mask[:, :7].sum() > 0
    assert mask[:, 8:].sum() > 0
    assert (mask[:, 6:9] == 0).all()


def test_topology_safe_clipping_splits_concave_component_without_bridging():
    pytest.importorskip("shapely")
    # A concave U clipped below the top bar becomes two disconnected legs.
    clipped = clip_geometry_polygons_to_rect([{
        "exterior": [(0, 0), (10, 0), (10, 10), (7, 10),
                     (7, 3), (3, 3), (3, 10), (0, 10)],
        "holes": [],
    }], (0, 5, 10, 10))
    assert len(clipped) == 2
    assert all(not polygon["holes"] for polygon in clipped)
    assert sorted(polygon_bounds_xywh([polygon["exterior"]])[0] for polygon in clipped) == [0.0, 7.0]


def test_tile_geometry_round_trip_is_explicit_and_never_translated_twice():
    pytest.importorskip("shapely")
    from backend.vision.schemas.panel_geometry import normalize_instance_geometry
    source = normalize_instance_geometry({
        "geometry_type": "MultiPolygon", "geometry_version": "solar-inspect.geometry.v1",
        "coordinate_space": "image_pixels_exif_oriented", "image_width": 100,
        "image_height": 80,
        "polygons": [
            {"exterior": [[10, 10], [30, 10], [30, 20], [10, 20]], "holes": []},
            {"exterior": [[40, 10], [60, 10], [60, 20], [40, 20]],
             "holes": [[[45, 12], [45, 16], [50, 16], [50, 12]]]},
        ], "bbox_xyxy": [10, 10, 60, 20], "mask_reference": None,
    })
    tile = image_geometry_to_tile(source, tile_bounds=(20, 0, 55, 30), image_size=(100, 80))
    assert tile["coordinate_space"] == "tile_pixels"
    assert len(tile["polygons"]) == 2
    assert tile["polygons"][1]["holes"]
    restored = tile_geometry_to_image(tile, image_size=(100, 80))
    assert restored["coordinate_space"] == "image_pixels_exif_oriented"
    assert restored["bbox_xyxy"] == [20.0, 10.0, 55.0, 20.0]
    with pytest.raises(ValueError, match="tile-local"):
        tile_geometry_to_image(restored, image_size=(100, 80))


def test_cross_seam_instances_clip_to_each_tile_without_joining():
    pytest.importorskip("shapely")
    from backend.vision.schemas.panel_geometry import normalize_instance_geometry
    source = normalize_instance_geometry({
        "geometry_type": "Polygon", "geometry_version": "solar-inspect.geometry.v1",
        "coordinate_space": "image_pixels_exif_oriented", "image_width": 100,
        "image_height": 40,
        "polygons": [{"exterior": [[40, 10], [60, 10], [60, 20], [40, 20]], "holes": []}],
        "bbox_xyxy": [40, 10, 60, 20], "mask_reference": None,
    })
    left = image_geometry_to_tile(source, tile_bounds=(0, 0, 50, 40), image_size=(100, 40))
    right = image_geometry_to_tile(source, tile_bounds=(50, 0, 100, 40), image_size=(100, 40))
    left_image = tile_geometry_to_image(left, image_size=(100, 40))
    right_image = tile_geometry_to_image(right, image_size=(100, 40))
    assert left_image["bbox_xyxy"] == [40.0, 10.0, 50.0, 20.0]
    assert right_image["bbox_xyxy"] == [50.0, 10.0, 60.0, 20.0]


def test_partially_outside_polygon_is_clipped_to_image_without_negative_vertices():
    pytest.importorskip("shapely")
    clipped = clip_geometry_polygons_to_rect([{
        "exterior": [(-2, 2), (4, 2), (4, 8), (-2, 8)], "holes": [],
    }], (0, 0, 10, 10))
    assert len(clipped) == 1
    assert min(x for x, _ in clipped[0]["exterior"]) == 0
