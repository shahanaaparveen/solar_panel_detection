# Phase 8 official preprocessing and polygon lineage

**Status: RUNNING for the complete training dataset.** The isolated preprocessing image is built; an audited one-image pilot passes; the official crop scripts are now processing the twelve verified training stations into the external root `D:\SolarInspectData\phase8_2026-12-02\official_crops_v1`. The official source says released `.jpg` images are already undistorted and station `instances.json` contains COCO segmentation annotations. Do not repeat undistortion or reproject labels.

## Reviewed upstream workflow

The official PVDataset checkout is at `D:\SolarInspectTraining\repos\PVDataset`, revision `dcc12f74240eedfca02ce928e36467e36540873a`. Relevant sources: `docs/PREPROCESSING.md`, `docs/BENCHMARK.md`, `preprocess/crop.py`, `preprocess/crop_coco.py`, the Mask R-CNN config and `mmdetection/tools/big_image_inference_eval.py`.

The crop generator creates 512×512 windows at stride 448, aligning the last window to each image edge. Its image script excludes windows with at least 60% zero-valued channel samples unless `--crop-all` is set. The companion COCO cropper reuses actual image tiles, clips polygons by geometric intersection, translates them into patch coordinates, rasterizes them to compute patch area and bbox, retains multiple polygon components in one source instance, and records source annotation/image IDs. It skips invalid/degenerate shapes according to its configured policy, does not support polygon holes, and filters instances whose rasterized bbox width OR height is below 5 px. It emits reports for missing/extra crops and refuses to overwrite outputs.

Before running, extend/verify lineage output to include station ID, original image ID/name and dimensions, original annotation ID and polygon, crop ID, `(x,y,width,height)`, transformed polygon, transformed bbox/area and an explicit disposition for every source annotation/crop intersection. Audit zero-valued-window exclusions separately. Do not silently treat a skipped tiny/clipped/invalid instance as retained. Generate ground-truth overlays and inspect examples of full, boundary-crossing, small, multipart, partially visible and image-edge instances. Keep crop roots outside Git and partition by the versioned station manifest.

The official CLI shape (run only after all train stations pass audit, with fresh output folders) is:

```bash
python preprocess/crop.py --input-dir data/train/009 --output-dir data/train-crop/009 --extension .jpg
python preprocess/crop_coco.py --input-json data/train/009/instances.json --patch-image-dir data/train-crop/009/images --output-json data/train-crop/009/instances.json
```

The current run uses only the twelve official training stations and is logged at `D:\SolarInspectTraining\reports\phase8_full_crop_run.log`. Do not generate training crops from a test station. The full run is not accepted until every station command completes, source/crop annotation and image hashes are manifested, all geometry and skipped-object dispositions are audited, and representative ground-truth overlays are reviewed. Pilot evidence is documented in `phase8_crop_preparation_report.md`.
