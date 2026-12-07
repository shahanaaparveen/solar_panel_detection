# COCO polygon pipeline audit

## Implemented utilities

`backend/training/polygon_pipeline.py` validates COCO polygon fragments and finite coordinates, computes polygon bounds, clips each ring to a rectangular tile, translates between image and tile coordinate frames, serializes fragments, rasterizes one annotation through pycocotools, pastes a tile mask into a full-image canvas, and computes binary mask IoU. An annotation remains one instance; its fragments are unioned only while rasterizing that annotation. The module deliberately rejects RLE instead of treating it as polygon input.

Focused tests are in `backend/tests/test_polygon_pipeline.py`. In the separate training environment, `python -m pytest -q backend\tests\test_polygon_pipeline.py` produced **12 passed, 1 NumPy/pycocotools deprecation warning**. A real-source smoke check selected 12 annotations across train stations 009/018/033 and diagnostic test station 024; the rasterized mask areas exactly matched each stored COCO area (12/12, mean absolute area delta 0). Evidence data is at `D:\SolarInspectTraining\reports\pvis10k_polygon_pipeline_real_sample_phase5.json`; visual examples are in [the source overlay sheet](evidence/pvis10k_polygon_pipeline_source_overlays.png).

## Scope and limits

The four sampled archives each yielded single-fragment samples; the synthetic tests exercise multiple fragments. This is not an exhaustive multi-fragment prevalence audit. The checks do not train, predict, or establish mask quality. The current clipping helper uses Sutherland–Hodgman ring clipping; before using it as a general-purpose annotation converter, add QA for concave rings that may split into disconnected components at a tile boundary. Current tests cover a seam-crossing convex panel. No image tiling labels or model outputs have been generated from this helper.

The app's current detection schema can carry one polygon ring. The mapping normalizer also expects one ring and has no `MultiPolygon` contract. Therefore this utility is not wired to production model mapping; doing so before a real predictor and multi-fragment-safe contract are validated would misrepresent labels as predictions. PVIS-10K data is identified by its publisher as CC BY 4.0; retain attribution and verify the license for any other training asset.
