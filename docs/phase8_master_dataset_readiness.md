# Phase 8.3 master dataset readiness

**Status: PARTIAL; source training dataset is audited, but the official crop dataset is incomplete.** Do not start training until all twelve crop generations, independent audits, split checks and the master lineage manifest pass. The nine held-out official test stations remain sealed.

## Source-side verified totals

- Official PVIS-10K v1.0.0 training stations: 12.
- Source RGB images: 5,266.
- Source annotations: 1,578,541.
- All source images decode and match COCO dimensions; source polygon/raster audit passed.
- The official cropper uses 512×512 tiles, stride 448, edge-aligned final windows and its upstream empty-window/object-size rules.
- PVDataset preprocessing revision: `dcc12f74240eedfca02ce928e36467e36540873a`.

## Current crop state

Latest live snapshot: `D:\SolarInspectTraining\reports\phase8_crop_monitoring_snapshot.json`; log: `D:\SolarInspectTraining\reports\phase8_full_crop_run.log`; crop root: `D:\SolarInspectData\phase8_2026-12-02\official_crops_v1\train-crop`.

| Station | Crop generation | Independent audit | Current evidence |
|---|---|---|---|
| 009 | Complete | PASS | 6,264 tiles; 39,891 crop annotations; 16,697/16,697 source annotations represented; zero issues. |
| 010 | Complete | RUNNING | 39,852 tiles; 251,966 annotations; upstream report has no invalid/missing examples and no extra tile files. Audit has not returned. |
| 012 | RUNNING | Pending | Monitor snapshot at 2026-12-02T17:54:25Z: 12,122 files found; last progress line 12,034/105,732 (11.38%). |
| 016, 017, 018, 019, 020, 021, 029, 033, 034 | Not started | Pending | Sequential original crop container has not reached these stations. |

The snapshot at 17:54:25Z reported 80.58 GiB free, no preprocessing temporary files, an estimated 40,165,411,771 remaining crop JPEG bytes, and 33,472,418,885 bytes remaining after the estimate and its 12 GiB reserve. This is a projection from current mean tile size, not a guarantee; keep monitoring D: before and during annotation JSON writes, audits and manifests. Do not remove the archives or extracted sources.

## Counts intentionally not asserted yet

Full generated crop count, crop annotation count, unique retained source objects, clipping/discard totals, category distribution, object-size distribution, empty-crop totals, crop tree size and master manifest hash are not known until all stations finish. Station 010's upstream report currently records 110,109 source annotations, 39,852 expected patches, 251,966 retained crop annotations, 13,028 empty annotation tiles, 6,093 no-intersection events, 5,782 below-minimum-bbox filters, 884 zero-pixel masks, and zero extra patch files. These are station-specific upstream counts, not global totals.

## Training gate

The development split remains station-disjoint: fit 009/018, validation 033, with the other nine training stations excluded from preliminary model selection. Final benchmark training uses all twelve stations only after the development schedule is frozen. The nine official final test stations remain untouched. The Linux/CUDA training scaffold is prepared but not verified; current host has no CUDA GPU. No segmentation checkpoint, genuine inference, or accuracy metric exists. See [GPU training handoff](phase8_gpu_training_handoff.md) and [official configuration readiness](phase8_mmdetection_readiness.md).
