# Phase 8 training dataset audit

**Status: PASS for programmatic 12-station data and geometry integrity checks.** The publisher split and metadata were read from local official PVDataset revision `dcc12f74240eedfca02ce928e36467e36540873a`. All twelve station COCO files cover the expected 5,266 images and 1,578,541 instances. The archive audit reports zero malformed records. The deeper geometry audit found zero duplicate IDs, missing image references, category errors, invalid/nonfinite/out-of-image polygon coordinates, empty masks, or disagreement between published COCO area/bbox and `pycocotools` rasterized masks. Reports: `D:\SolarInspectTraining\reports\phase8_annotation_audit_12_of_12.json` and `D:\SolarInspectTraining\reports\phase8_mask_geometry_audit_12_of_12.json`.

The audit found COCO bbox versus continuous polygon-envelope differences: **144,252/1,578,541 annotations (9.14%) exceed 1 px** on at least one bbox edge; the largest is **43.08 px** (station 019). These are not rasterized-mask inconsistencies: every one of the 1,578,541 published COCO areas and bboxes exactly matches the `pycocotools` rasterized masks, and all polygon rings pass the topology/coordinate checks. Four high-delta examples (stations 009, 012, 019, 029) were individually inspected and also matched. This is the expected distinction between continuous polygon envelopes and raster pixel bounds. No bbox or polygon was modified.

The full 12-station image audit decoded all **5,266/5,266** images with no decode or COCO-dimension issues. It found zero exact duplicate groups and seven pHash near-duplicate candidates (64-bit DCT hash, Hamming threshold 4). All seven pairs were manually reviewed: they are adjacent overlapping survey captures with small viewpoint changes, not duplicate copies. Their source-station grouping remains intact. Machine-readable image manifest and pair evidence: `D:\SolarInspectTraining\reports\phase8_image_audit_12_of_12.json`; contact sheet: `D:\SolarInspectTraining\reports\phase8_near_duplicate_review.jpg`.

## Official training stations

All are in Ningbo, China; version 1.0.0. Station camera metadata records DJI Mavic 3E, multi-angle, rooftop PV, nominal 20 m above roof, 80% forward and 70% side overlap. Acquisition month varies by station, see upstream `metadata/station_metadata.csv`.

| Station | Images | Instances | Empty images | Instances/image mean |
|---|---:|---:|---:|---:|
| 009 | 58 | 16,697 | 0 | 287.88 |
| 010 | 369 | 110,109 | 8 | 298.40 |
| 012 | 979 | 450,500 | 40 | 460.16 |
| 016 | 327 | 99,373 | 21 | 303.89 |
| 017 | 508 | 80,835 | 8 | 159.12 |
| 018 | 224 | 34,709 | 18 | 154.95 |
| 019 | 492 | 69,384 | 40 | 141.02 |
| 020 | 527 | 96,650 | 9 | 183.40 |
| 021 | 889 | 82,394 | 250 | 92.68 |
| 029 | 289 | 41,691 | 1 | 144.26 |
| 033 | 142 | 18,675 | 26 | 131.51 |
| 034 | 462 | 477,524 | 6 | 1,033.60 |
| **Total** | **5,266** | **1,578,541** | **427** | — |

Publisher metadata defines a single class, `pv_panel` (COCO category ID 1 in the official release). All twelve COCO files have passed unique ID/reference/category/polygon/coordinate/raster area-bbox checks. All 5,266 images decoded and match COCO dimensions. Exact SHA-256 comparison found zero duplicate groups; perceptual hashing identified seven candidates, all manually reviewed as adjacent overlapping survey views rather than duplicate copies. Full raster-mask report: `D:\SolarInspectTraining\reports\phase8_mask_geometry_audit_12_of_12.json`; image audit: `D:\SolarInspectTraining\reports\phase8_image_audit_12_of_12.json`.

## Guardrails

- Keep sites grouped by station for every training and validation experiment.
- The nine official final stations remain sealed and physically separate. Do not use test images, labels, hashes, crops or metrics for tuning.
- Station 024 is a previously used diagnostic test site, not a final test station and not part of the official training split.
- Treat missing/invalid polygons as audit findings; do not synthesize or silently repair labels.
- Preserve source image ID, dimensions, station and annotation ID in generated crop lineage.

The official crop scripts are currently generating crops to `D:\SolarInspectData\phase8_2026-12-02\official_crops_v1`; full output COCO geometry and lineage audit is pending crop completion. Source labels were not modified. See `phase8_crop_preparation_report.md` for the pilot results and current run log.
