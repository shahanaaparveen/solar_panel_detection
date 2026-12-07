# Phase 13 geometry and mapping integration

MMDetection instance masks now enter the same `tile_mask_to_image_geometry` conversion used by the existing segmentation flow. The conversion carries tile origin exactly once, preserves disconnected components and holes, and emits original EXIF-oriented image-pixel geometry. Invalid or mismatched mask dimensions fail the inference path; no bounding-box-only pseudo-panel is made from a malformed mask.

The existing `panel_record` → mapping/numbering pipeline is reused. Panel rows retain `geometry_v2`, instance/detection ID, class/confidence, model version/framework/checkpoint hash, source image and job/project IDs. Panel-run persistence continues to use `{projectId,imageId,jobId}` identity. The standalone panels endpoint accepts an optional job ID and writes under that key.

Tests cover mask components/holes, invalid dimensions, image-frame bounds and ID/job isolation. Tests use fixture masks; no real Mask R-CNN prediction has entered mapping.
