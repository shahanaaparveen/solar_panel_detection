"""Conversion of full-resolution per-instance masks to versioned image geometry."""
from __future__ import annotations

import cv2
import numpy as np

from ..schemas.panel_geometry import COORDINATE_SPACE, GEOMETRY_VERSION


def tile_mask_to_image_geometry(mask, *, tile_origin: tuple[int, int],
                                tile_size: tuple[int, int],
                                image_size: tuple[int, int]) -> dict | None:
    """Lift an already tile-resolution binary/probability mask into the image frame.

    Resizing is intentionally forbidden: model adapters must provide masks in
    the actual source tile pixel grid or implement and record a separate inverse
    resize transform.
    """
    width, height = map(int, image_size)
    tile_width, tile_height = map(int, tile_size)
    x0, y0 = map(int, tile_origin)
    array = np.asarray(mask)
    if array.ndim != 2 or array.shape != (tile_height, tile_width):
        raise ValueError("Instance mask dimensions must exactly match the source tile; no implicit resize is allowed.")
    if not np.isfinite(array).all():
        raise ValueError("Instance mask contains non-finite values.")
    if not (0 <= x0 < x0 + tile_width <= width and 0 <= y0 < y0 + tile_height <= height):
        raise ValueError("Tile origin and size lie outside the source image.")
    binary = (array >= 0.5).astype(np.uint8)
    if not binary.any():
        return None
    contours, hierarchy = cv2.findContours(binary.copy(), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hierarchy is None:
        return None
    hierarchy = hierarchy[0]
    polygons = []
    for index, contour in enumerate(contours):
        if hierarchy[index][3] != -1:
            continue
        exterior = (contour.reshape(-1, 2) + np.asarray([x0, y0])).astype(float).tolist()
        if len(exterior) < 3:
            continue
        holes = []
        child = int(hierarchy[index][2])
        while child != -1:
            ring = (contours[child].reshape(-1, 2) + np.asarray([x0, y0])).astype(float).tolist()
            if len(ring) >= 3:
                holes.append(ring)
            child = int(hierarchy[child][0])
        polygons.append({"exterior": exterior, "holes": holes})
    if not polygons:
        return None
    x, y, w, h = cv2.boundingRect(np.argwhere(binary > 0)[:, ::-1].astype(np.int32).reshape(-1, 1, 2))
    # boundingRect on point centers returns exclusive width/height, matching
    # xyxy pixel extents while polygon vertices remain pixel-center coordinates.
    return {
        "geometry_type": "Polygon" if len(polygons) == 1 else "MultiPolygon",
        "geometry_version": GEOMETRY_VERSION, "coordinate_space": COORDINATE_SPACE,
        "image_width": width, "image_height": height, "polygons": polygons,
        "bbox_xyxy": [float(x0 + x), float(y0 + y), float(x0 + x + w), float(y0 + y + h)],
        "mask_reference": None,
        "transform_history": [{
            "operation": "tile_mask_to_image_geometry",
            "tile_origin_xy": [x0, y0], "tile_size_wh": [tile_width, tile_height],
            "source_image_size_wh": [width, height],
            "raster_to_polygon": "opencv_findContours_RETR_CCOMP_pixel_centers",
        }],
    }
