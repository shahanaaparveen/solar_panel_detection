# Tile geometry validation report

## Implemented and tested

`backend/training/polygon_pipeline.py` now provides explicit image-to-tile clipping/translation and tile-to-image translation, robust Shapely intersection that preserves disconnected components and holes, COCO polygon rasterization, mask-to-component conversion, image-frame mask lifting, exact tile-shape validation (no implicit resize), binary mask IoU, stable geometry fingerprints and confidence-ordered cross-tile duplicate suppression scoped by image/job/class. Separate mask detections are never unioned by the duplicate suppressor. `backend/vision/inference/segmentation_geometry.py` converts a full-resolution model mask into canonical image geometry; the adapter retains multiple components and holes. Legacy `masks.xy` can still be carried, with a status indicating that the single-component fallback was used.

Automated cases cover multiple components, explicit holes, seam crossing in two tiles, image-edge clipping, irregular tile dimensions, bounds/coordinate conversion, one-time translation, duplicate suppression in the same job but not another job, invalid masks, geometry fingerprint invariance, and raster/polygon conversion. See `backend/tests/test_polygon_pipeline.py` and `backend/tests/test_segmentation_contract.py`.

## Evidence and limits

The external training environment ran the final focused downloader + archive + contract + polygon tests: **32 passed, 1 pycocotools deprecation warning**. The full backend suite reported in the acceptance report also passed. Binary mask to polygon uses OpenCV contours at pixel centers, so it is a vector approximation of raster coverage; the half-open mask bounding box remains separately encoded. Overlap deduplication tests use synthetic masks only. No genuine model mask, real large-image tiled output, runtime latency or cross-tile error rate is available.

Topology-safe clipping requires Shapely, now declared as a backend dependency. This prevents Sutherland-Hodgman from silently bridging a concave intersection that splits into disconnected components.
