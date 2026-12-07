"""Geometry-preserving helpers for COCO PV instance polygons and image tiles.

Coordinates are continuous source-image pixels with origin at upper-left.
Each COCO annotation stays a separate instance. Multiple polygon fragments in
one annotation are unioned only when a binary instance mask is requested.
"""
from __future__ import annotations

import math
from typing import Iterable, Sequence


Point = tuple[float, float]
Ring = list[Point]
PolygonFragments = list[Ring]


def _positive_size(width: int, height: int) -> None:
    if not isinstance(width, int) or not isinstance(height, int) or width <= 0 or height <= 0:
        raise ValueError("Image width and height must be positive integers.")


def parse_coco_polygons(segmentation: object) -> PolygonFragments:
    """Validate and return all polygon fragments for one COCO annotation.

    RLE dictionaries are deliberately rejected here; callers must decode RLE
    through pycocotools instead of accidentally treating it as polygon data.
    """
    if not isinstance(segmentation, list) or not segmentation:
        raise ValueError("COCO polygon segmentation must be a non-empty list of coordinate lists.")
    fragments: PolygonFragments = []
    for index, raw in enumerate(segmentation):
        if not isinstance(raw, (list, tuple)) or len(raw) < 6 or len(raw) % 2:
            raise ValueError(f"Polygon fragment {index} must contain at least three x/y pairs.")
        values = [float(value) for value in raw]
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"Polygon fragment {index} contains a non-finite coordinate.")
        points = list(zip(values[0::2], values[1::2]))
        if len(set(points)) < 3 or abs(_signed_area(points)) <= 1e-9:
            raise ValueError(f"Polygon fragment {index} is degenerate.")
        fragments.append(points)
    return fragments


def _signed_area(ring: Sequence[Point]) -> float:
    return 0.5 * sum(
        ring[i][0] * ring[(i + 1) % len(ring)][1]
        - ring[(i + 1) % len(ring)][0] * ring[i][1]
        for i in range(len(ring))
    )


def polygon_bounds_xywh(fragments: Sequence[Sequence[Point]]) -> list[float]:
    """Return continuous axis-aligned [x, y, width, height] bounds."""
    points = [point for fragment in fragments for point in fragment]
    if not points:
        raise ValueError("Cannot derive bounds from empty polygon fragments.")
    x0 = min(point[0] for point in points)
    y0 = min(point[1] for point in points)
    x1 = max(point[0] for point in points)
    y1 = max(point[1] for point in points)
    if x1 <= x0 or y1 <= y0:
        raise ValueError("Polygon bounds are degenerate.")
    return [x0, y0, x1 - x0, y1 - y0]


def _clip_edge(ring: Sequence[Point], *, inside, intersect) -> Ring:
    if not ring:
        return []
    output: Ring = []
    previous = ring[-1]
    previous_inside = inside(previous)
    for current in ring:
        current_inside = inside(current)
        if current_inside:
            if not previous_inside:
                output.append(intersect(previous, current))
            output.append(current)
        elif previous_inside:
            output.append(intersect(previous, current))
        previous, previous_inside = current, current_inside
    return output


def clip_ring_to_rect(ring: Sequence[Point], rect: tuple[float, float, float, float]) -> Ring:
    """Clip one simple ring to continuous (left, top, right, bottom) bounds."""
    left, top, right, bottom = map(float, rect)
    if right <= left or bottom <= top:
        raise ValueError("Clip rectangle must have positive width and height.")

    def vertical(x: float, a: Point, b: Point) -> Point:
        if b[0] == a[0]:
            return (x, a[1])
        t = (x - a[0]) / (b[0] - a[0])
        return (x, a[1] + t * (b[1] - a[1]))

    def horizontal(y: float, a: Point, b: Point) -> Point:
        if b[1] == a[1]:
            return (a[0], y)
        t = (y - a[1]) / (b[1] - a[1])
        return (a[0] + t * (b[0] - a[0]), y)

    clipped = list(ring)
    clipped = _clip_edge(clipped, inside=lambda p: p[0] >= left,
                         intersect=lambda a, b: vertical(left, a, b))
    clipped = _clip_edge(clipped, inside=lambda p: p[0] <= right,
                         intersect=lambda a, b: vertical(right, a, b))
    clipped = _clip_edge(clipped, inside=lambda p: p[1] >= top,
                         intersect=lambda a, b: horizontal(top, a, b))
    clipped = _clip_edge(clipped, inside=lambda p: p[1] <= bottom,
                         intersect=lambda a, b: horizontal(bottom, a, b))
    if len(set(clipped)) < 3 or abs(_signed_area(clipped)) <= 1e-9:
        return []
    return clipped


def clip_fragments_to_rect(
    fragments: Sequence[Sequence[Point]], rect: tuple[float, float, float, float]
) -> PolygonFragments:
    """Clip every COCO fragment separately; preserve disconnected clip results.

    Shapely is part of the upstream preprocessing environment and is required
    here to avoid silently bridging disconnected intersections of concave rings.
    """
    clipped = clip_geometry_polygons_to_rect(
        [{"exterior": list(ring), "holes": []} for ring in fragments], rect
    )
    return [polygon["exterior"] for polygon in clipped]


def clip_geometry_polygons_to_rect(
    polygons: Sequence[dict], rect: tuple[float, float, float, float]
) -> list[dict]:
    """Robustly clip Polygon/MultiPolygon components, preserving holes/splits.

    Each input component remains part of its original object; disconnected
    intersections become multiple polygon components, never joined by a false
    boundary bridge. Shapely is required and absence raises a clear error.
    """
    try:
        from shapely.geometry import Polygon, box
    except ImportError as exc:
        raise RuntimeError("Shapely is required for topology-safe polygon clipping.") from exc
    left, top, right, bottom = map(float, rect)
    if right <= left or bottom <= top:
        raise ValueError("Clip rectangle must have positive width and height.")
    clip = box(left, top, right, bottom)
    output = []
    for item in polygons:
        exterior = item.get("exterior")
        holes = item.get("holes", [])
        if not exterior:
            raise ValueError("Polygon component has no exterior ring.")
        source = Polygon(exterior, holes)
        if source.is_empty or not source.is_valid or source.area <= 0:
            raise ValueError("Polygon component is empty or topologically invalid.")
        intersection = source.intersection(clip)
        geoms = list(intersection.geoms) if hasattr(intersection, "geoms") else [intersection]
        for geometry in geoms:
            if geometry.geom_type != "Polygon" or geometry.is_empty or geometry.area <= 0:
                continue
            ext = list(geometry.exterior.coords)
            if ext and ext[0] == ext[-1]:
                ext.pop()
            interior_rings = []
            for interior in geometry.interiors:
                ring = list(interior.coords)
                if ring and ring[0] == ring[-1]:
                    ring.pop()
                interior_rings.append(ring)
            output.append({"exterior": [(float(x), float(y)) for x, y in ext],
                           "holes": [[(float(x), float(y)) for x, y in ring]
                                     for ring in interior_rings]})
    return output


def coco_polygons_to_tile(
    segmentation: object,
    *,
    tile_bounds: tuple[int, int, int, int],
    image_size: tuple[int, int],
) -> PolygonFragments:
    """Clip a source COCO segmentation to a tile and return tile-local points.

    ``tile_bounds`` is ``(x0, y0, x1, y1)`` with exclusive right/bottom edge,
    matching array slicing. ``image_size`` is ``(width, height)``.
    """
    width, height = image_size
    _positive_size(width, height)
    x0, y0, x1, y1 = tile_bounds
    if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
        raise ValueError("Tile bounds must be a non-empty rectangle inside the source image.")
    source_fragments = parse_coco_polygons(segmentation)
    clipped = clip_fragments_to_rect(source_fragments, (x0, y0, x1, y1))
    return [[(x - x0, y - y0) for x, y in ring] for ring in clipped]


def tile_polygons_to_coco(
    fragments: Sequence[Sequence[Point]],
    *,
    tile_origin: tuple[int, int],
    tile_size: tuple[int, int],
    image_size: tuple[int, int],
) -> PolygonFragments:
    """Map tile-local masks/polygons back to the original image coordinates."""
    width, height = image_size
    tile_width, tile_height = tile_size
    _positive_size(width, height)
    _positive_size(tile_width, tile_height)
    x0, y0 = tile_origin
    if x0 < 0 or y0 < 0 or x0 + tile_width > width or y0 + tile_height > height:
        raise ValueError("Tile origin and size lie outside the source image.")
    translated = [[(float(x) + x0, float(y) + y0) for x, y in ring] for ring in fragments]
    return clip_fragments_to_rect(translated, (0, 0, width, height))


def flatten_coco_polygons(fragments: Sequence[Sequence[Point]]) -> list[list[float]]:
    """Serialize validated fragments as COCO's flat list-of-lists format."""
    return [[value for point in ring for value in point] for ring in fragments]


def rasterize_coco_instance(segmentation: object, *, width: int, height: int):
    """Rasterize all fragments of one instance using COCO's polygon rules.

    Requires pycocotools in the isolated training environment. Returns a uint8
    HxW array. It never combines separate annotation records.
    """
    _positive_size(width, height)
    from pycocotools import mask as mask_utils
    fragments = flatten_coco_polygons(parse_coco_polygons(segmentation))
    rles = mask_utils.frPyObjects(fragments, height, width)
    merged = mask_utils.merge(rles)
    return mask_utils.decode(merged).astype("uint8")


def binary_mask_bbox(mask) -> list[int] | None:
    """Return mask bounds as integer xyxy with exclusive x2/y2, or None."""
    import numpy as np
    array = np.asarray(mask)
    if array.ndim != 2:
        raise ValueError("A binary instance mask must be a 2D array.")
    ys, xs = np.nonzero(array)
    if not len(xs):
        return None
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def paste_tile_mask(mask, *, tile_bounds: tuple[int, int, int, int], image_size: tuple[int, int]):
    """Paste one tile mask into a zero-filled source-size mask without scaling."""
    import numpy as np
    width, height = image_size
    _positive_size(width, height)
    x0, y0, x1, y1 = tile_bounds
    local = np.asarray(mask, dtype=np.uint8)
    if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
        raise ValueError("Tile bounds must be inside the source image.")
    if local.shape != (y1 - y0, x1 - x0):
        raise ValueError("Tile mask shape does not match the specified tile bounds.")
    canvas = np.zeros((height, width), dtype=np.uint8)
    canvas[y0:y1, x0:x1] = local > 0
    return canvas


def mask_iou(mask_a, mask_b) -> float:
    """Calculate binary mask IoU for two masks in the same coordinate frame."""
    import numpy as np
    a, b = np.asarray(mask_a, dtype=bool), np.asarray(mask_b, dtype=bool)
    if a.shape != b.shape or a.ndim != 2:
        raise ValueError("Mask IoU requires equally sized 2D masks in the same frame.")
    union = int(np.logical_or(a, b).sum())
    return float(np.logical_and(a, b).sum()) / union if union else 1.0


def mask_to_polygon_components(mask, *, min_area: float = 0.0) -> list[dict]:
    """Trace a binary mask into exterior rings and direct child holes.

    OpenCV contour coordinates refer to integer pixel centers. This is an
    explicit raster-to-vector conversion, so it does not preserve subpixel
    boundaries. Nested islands are returned as their own polygon components.
    """
    import cv2
    import numpy as np
    array = np.asarray(mask, dtype=np.uint8)
    if array.ndim != 2 or not array.size or not np.isin(array, [0, 1]).all():
        raise ValueError("Mask-to-polygon conversion requires a non-empty 2D binary mask.")
    contours, hierarchy = cv2.findContours(array, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        return []
    hierarchy = hierarchy[0]
    components = []
    for index, contour in enumerate(contours):
        if hierarchy[index][3] != -1 or abs(cv2.contourArea(contour)) < min_area:
            continue
        exterior = contour.reshape(-1, 2).astype(float).tolist()
        if len(exterior) < 3:
            continue
        holes = []
        child = int(hierarchy[index][2])
        while child != -1:
            hole = contours[child].reshape(-1, 2).astype(float).tolist()
            if len(hole) >= 3:
                holes.append(hole)
            child = int(hierarchy[child][0])
        components.append({"exterior": exterior, "holes": holes})
    return components


def mask_prediction_to_geometry(mask, *, tile_bounds: tuple[int, int, int, int],
                                image_size: tuple[int, int], mask_reference: dict | None = None) -> dict | None:
    """Lift a tile-local binary mask once, then return full-image v1 geometry."""
    from backend.vision.schemas.panel_geometry import (
        COORDINATE_SPACE, GEOMETRY_VERSION,
    )
    width, height = image_size
    full_mask = paste_tile_mask(mask, tile_bounds=tile_bounds, image_size=image_size)
    components = mask_to_polygon_components(full_mask)
    if not components:
        return None
    bbox = binary_mask_bbox(full_mask)
    return {
        "geometry_type": "Polygon" if len(components) == 1 else "MultiPolygon",
        "geometry_version": GEOMETRY_VERSION,
        "coordinate_space": COORDINATE_SPACE,
        "image_width": width, "image_height": height,
        "polygons": components,
        "bbox_xyxy": [float(value) for value in bbox],
        "mask_reference": mask_reference,
    }


def deduplicate_overlapping_tile_instances(predictions: Sequence[dict], *, mask_iou_threshold: float = 0.5) -> list[dict]:
    """Suppress high-IoU same-class tile duplicates in a shared full-image frame.

    Callers must first lift every local tile mask to the same original-image
    dimensions. The method suppresses a duplicate; it never unions separate
    panel predictions or merges distinct physical instances.
    """
    if not 0.0 <= mask_iou_threshold <= 1.0:
        raise ValueError("mask_iou_threshold must be in [0, 1].")
    ordered = sorted(predictions, key=lambda item: float(item.get("confidence", 0.0)), reverse=True)
    kept = []
    for candidate in ordered:
        mask = candidate.get("mask_array")
        if mask is None:
            raise ValueError("Tile duplicate suppression requires full-image mask_array values.")
        for existing in kept:
            if (candidate.get("class_id") == existing.get("class_id")
                    and candidate.get("image_id") == existing.get("image_id")
                    and candidate.get("job_id") == existing.get("job_id")
                    and mask_iou(mask, existing["mask_array"]) >= mask_iou_threshold):
                break
        else:
            kept.append(candidate)
    return kept


def geometry_fingerprint(geometry: dict, *, precision: int = 4) -> str:
    """Stable fingerprint for exact component geometry (not a shape-IoU metric)."""
    import hashlib
    import json
    from backend.vision.schemas.panel_geometry import normalize_instance_geometry
    normalized = normalize_instance_geometry(geometry)
    def ring_key(ring):
        points = [(round(x, precision), round(y, precision)) for x, y in ring]
        rotations = [tuple(points[i:] + points[:i]) for i in range(len(points))]
        reverse = list(reversed(points))
        rotations.extend(tuple(reverse[i:] + reverse[:i]) for i in range(len(reverse)))
        return min(rotations)
    polygons = []
    for polygon in normalized["polygons"]:
        polygons.append((ring_key(polygon["exterior"]), tuple(sorted(ring_key(h) for h in polygon["holes"]))))
    payload = json.dumps(sorted(polygons), separators=(",", ":"), default=list)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def image_geometry_to_tile(geometry: dict, *, tile_bounds: tuple[int, int, int, int],
                          image_size: tuple[int, int]) -> dict | None:
    """Clip image-pixel Polygon/MultiPolygon geometry and translate once to tile pixels."""
    from backend.vision.schemas.panel_geometry import (
        GEOMETRY_VERSION, normalize_instance_geometry,
    )
    width, height = image_size
    normalized = normalize_instance_geometry(geometry, image_width=width, image_height=height)
    if normalized["coordinate_space"] != "image_pixels_exif_oriented":
        raise ValueError("image_geometry_to_tile requires original-image coordinates.")
    x0, y0, x1, y1 = tile_bounds
    if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
        raise ValueError("Tile bounds must be inside the source image.")
    clipped = clip_geometry_polygons_to_rect(normalized["polygons"], (x0, y0, x1, y1))
    if not clipped:
        return None
    local = [{
        "exterior": [(x - x0, y - y0) for x, y in poly["exterior"]],
        "holes": [[(x - x0, y - y0) for x, y in hole] for hole in poly["holes"]],
    } for poly in clipped]
    points = [point for poly in local for point in poly["exterior"]]
    history = list(normalized.get("transform_history", [])) + [{
        "operation": "image_to_tile", "from": "image_pixels_exif_oriented",
        "to": "tile_pixels", "tile_origin_xy": [x0, y0],
        "tile_size_wh": [x1 - x0, y1 - y0], "source_image_size_wh": [width, height],
    }]
    return {
        "geometry_type": "Polygon" if len(local) == 1 else "MultiPolygon",
        "geometry_version": GEOMETRY_VERSION, "coordinate_space": "tile_pixels",
        "image_width": x1 - x0, "image_height": y1 - y0,
        "source_image_width": width, "source_image_height": height,
        "tile_origin_xy": [x0, y0], "polygons": local,
        "bbox_xyxy": [min(p[0] for p in points), min(p[1] for p in points),
                      max(p[0] for p in points), max(p[1] for p in points)],
        "mask_reference": None, "transform_history": history,
    }


def tile_geometry_to_image(geometry: dict, *, image_size: tuple[int, int]) -> dict:
    """Translate tile-pixel geometry back once to the original-image coordinate frame."""
    from backend.vision.schemas.panel_geometry import (
        GEOMETRY_VERSION, normalize_instance_geometry,
    )
    width, height = image_size
    normalized = normalize_instance_geometry(geometry)
    if normalized["coordinate_space"] != "tile_pixels":
        raise ValueError("tile_geometry_to_image requires tile-local coordinates.")
    if (normalized["source_image_width"], normalized["source_image_height"]) != (width, height):
        raise ValueError("Source image dimensions disagree with the tile geometry.")
    if normalized["transform_history"] and normalized["transform_history"][-1].get("operation") == "tile_to_image":
        raise ValueError("This geometry has already been translated to image coordinates.")
    x0, y0 = normalized["tile_origin_xy"]
    translated = [{
        "exterior": [(x + x0, y + y0) for x, y in poly["exterior"]],
        "holes": [[(x + x0, y + y0) for x, y in hole] for hole in poly["holes"]],
    } for poly in normalized["polygons"]]
    clipped = clip_geometry_polygons_to_rect(translated, (0, 0, width, height))
    points = [point for poly in clipped for point in poly["exterior"]]
    history = list(normalized["transform_history"]) + [{
        "operation": "tile_to_image", "from": "tile_pixels",
        "to": "image_pixels_exif_oriented", "tile_origin_xy": [x0, y0],
        "source_image_size_wh": [width, height],
    }]
    return {
        "geometry_type": "Polygon" if len(clipped) == 1 else "MultiPolygon",
        "geometry_version": GEOMETRY_VERSION,
        "coordinate_space": "image_pixels_exif_oriented",
        "image_width": width, "image_height": height, "polygons": clipped,
        "bbox_xyxy": [min(p[0] for p in points), min(p[1] for p in points),
                      max(p[0] for p in points), max(p[1] for p in points)],
        "mask_reference": None, "transform_history": history,
    }
