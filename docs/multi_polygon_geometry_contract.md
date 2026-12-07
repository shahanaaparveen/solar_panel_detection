# Multi-polygon geometry contract

## Canonical v1

`backend/vision/schemas/panel_geometry.py` defines `solar-inspect.geometry.v1`:

```json
{
  "geometry_type": "Polygon | MultiPolygon",
  "geometry_version": "solar-inspect.geometry.v1",
  "coordinate_space": "image_pixels_exif_oriented | tile_pixels",
  "image_width": 4000,
  "image_height": 3000,
  "polygons": [{"exterior": [[10.0, 10.0], [20.0, 10.0], [20.0, 20.0]], "holes": []}],
  "bbox_xyxy": [10.0, 10.0, 20.0, 20.0],
  "mask_reference": null,
  "transform_history": []
}
```

One geometry object is one predicted physical instance. `polygons` are disconnected components of that one object; hole rings belong to a component. Separate panel instances are separate prediction records. The mapper never unions detections into one physical instance. The canonical shape contains pixel coordinates and explicit space; it rejects normalized YOLO or tile coordinates at the original-image mapping boundary.

## Coordinates and boxes

- Origin is the upper-left. X increases right and Y down.
- Original-image coordinates are after EXIF orientation. Coordinates are continuous pixel-edge space for model boxes and source polygons; mask-traced polygon vertices are OpenCV pixel-center coordinates, recorded in transform history.
- Polygon rings are open lists of at least three finite distinct `[x,y]` points. Winding is preserved and is not used to identify holes; holes are explicit.
- `bbox_xyxy` is pixel `[left, top, right, bottom]` with half-open right/bottom pixel extents for raster-derived masks. It must enclose every component and lie inside its frame.
- COCO `bbox=[x,y,width,height]`, model `xyxy`, and normalized YOLO `[cx,cy,w,h]` have explicit named adapters. No conversion infers a source convention.
- A tile geometry declares `coordinate_space=tile_pixels`, tile dimensions in `image_width/height`, original dimensions in `source_image_width/height`, and `tile_origin_xy`. `image_geometry_to_tile` and `tile_geometry_to_image` update `transform_history`; a tile geometry cannot be mapped until translated back. The adapter rejects a second tile-to-image translation.

## Legacy compatibility

Existing records keep the legacy `geometry` field as the first exterior ring. New records add the complete `geometry_v2`, including all components/holes, and continue to expose the legacy ring to current clustering, display, and report consumers. Existing persisted documents are read without migration. A legacy ring is normalized to a one-component v1 geometry when image dimensions are known; no synthetic image dimensions are guessed when they are absent.

The current legacy algorithms use the primary exterior for consumers that only understand one ring. New clustering extent calculations use all exterior components. This compatibility bridge does not make all downstream association or GIS consumers fully hole-aware; callers requiring exact region overlap should consume `geometry_v2` or its referenced mask.
