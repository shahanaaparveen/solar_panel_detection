# Phase 8 crop preparation report

**Status: PARTIAL; official crop generation is active at station 012.** Station 009's independent crop geometry/file/lineage audit passed. Station 010 crop generation completed (39,852 tiles and 251,966 crop annotations); its independent audit is still running. The upstream pipeline is pinned to PVDataset revision `dcc12f74240eedfca02ce928e36467e36540873a`. The isolated CPU preprocessing image was built and smoke-checked (GDAL 3.4.1, Shapely 2.0.7, pandas 2.2.3, pycocotools 2.0.10); it is separate from the FastAPI environment.

## Full official crop run

The official `preprocess/crop.py` and `preprocess/crop_coco.py` loop was launched against only the verified training tree. Output is external to Git at `D:\SolarInspectData\phase8_2026-12-02\official_crops_v1`; live log: `D:\SolarInspectTraining\reports\phase8_full_crop_run.log`; launcher script: `D:\SolarInspectTraining\run_phase8_crops.sh`. Station 009 completed both commands: 6,264 tiles, 39,891 crop annotations, zero missing/extra tiles and zero invalid source instances; the upstream report records 118 zero-pixel mask events and 768 width/height-under-5 filters. Its independent audit verifies 16,697/16,697 source annotations, zero missing/unlisted/duplicate files, zero raster area/bbox differences, and zero geometry issues. Station 010 completed at 17:14:42Z with 39,852 tiles and 251,966 annotations; its independent audit is still running. At the 17:54:25Z monitor snapshot, station 012 had 12,122 JPEGs on disk and the last log progress was 12,034/105,732 tiles (11.38%). Stations are processed in order 009, 010, 012, 016, 017, 018, 019, 020, 021, 029, 033, 034. A station is not complete until both image and COCO crop commands finish.

All 5,266 training images are 5,280×3,956 pixels. The official 512×512 crop size and 448 stride yield 12×9 = 108 candidate windows per image (568,728 in total before the official empty-window rule). The one-image pilot generated 108 JPEGs totaling 10,650,898 bytes, giving a rough full-output estimate of 56 GB. At launch, D: had 85.28 GB free. Do not claim the full crop tree is complete while the process is active. If the process stops, preserve all partial station folders and log; resume only into a fresh output root or explicitly reconcile completed station outputs first because upstream refuses to overwrite existing folders.

## Validated one-image pilot

Source: station 009, image ID 9 (`DJI_20250724103316_0065_V.jpg`, 5,280×3,956, 171 source annotations). Official crop scripts generated 108 tiles and 494 tile annotations. All 171 source annotation IDs appear at least once; overlapping windows replicate clipped instances by design. The crop report recorded 21 empty annotation tiles, 10 below-5-pixel crop instances, 6 no-intersection events, 0 missing/extra tiles, 0 invalid source instances, 0 missing crop files, and 0 pixel-area crop events.

Independent audit at `D:\SolarInspectTraining\reports\phase8_crop_geometry_audit_pilot_009.json` reports:

- 171/171 source annotations represented; no source annotation without a retained crop.
- 0 patch annotation count mismatches, 0 rasterized area mismatches, 0 rasterized bbox mismatches, and 0 issues.
- 0 duplicate crop image IDs, duplicate crop annotation IDs, duplicate crop filenames, unlisted crop files, or missing crop files.
- Maximum polygon symmetric-difference area after inverse coordinate transform: 0.
- All 108 image windows compared with source pixels; mean absolute channel difference averaged 0.355, maximum patch mean 0.915, mean patch p95 1.620 (JPEG re-encoding explains the small pixel differences).

The reviewed overlay contact sheet is `D:\SolarInspectTraining\reports\phase8_gt_crop_overlay_pilot_009.png`. It shows sampled top-left, empty, and bottom-right tiles; polygon edges align to panel imagery, including image-edge polygons. Crop annotations preserve original image and annotation IDs, and overlapping crop copies remain traceable to their source instance.

## Official behavior and safeguards

The official cropper uses undistorted released JPEGs; it does not repeat undistortion. It creates 512×512 windows at stride 448 and edge-aligns the last window. By default it excludes image windows with at least 60% zero-valued channel samples. The COCO cropper intersects and clips polygons to each window, translates them into crop coordinates, rasterizes polygons for area/bbox, preserves multipart polygon components and source IDs, and filters instances if rasterized bbox width OR height is below 5 px. Overlap can yield multiple crop instances for one source panel; retain source ID and crop window for evaluation deduplication. Do not replace official polygons with bounding boxes or change zero-window/tiny-object rules without a separately versioned experiment.

## Reproduction

Use Docker image `solar-inspect-pvis-preprocess:phase8`, verified training input `D:\SolarInspectData\phase7_2026-12-01\official_train`, the pinned PVDataset checkout, and the fresh output root above. Exact launcher: `D:\SolarInspectTraining\run_phase8_crops.sh`. The full-run log is the authoritative record of station start/completion. After all stations finish, run the crop geometry/lineage audit across all station JSON files, reconcile official cropper dispositions, hash every output file, and regenerate the station/dataset manifest before marking F or L PASS.
