# Phase 8 training readiness

**Overall: PARTIAL.** The training-only acquisition and source-data audits pass. The official all-station crop run is active and has not completed; CUDA training is blocked on a compatible Linux GPU environment. No model, checkpoint, segmentation inference, metric, or accuracy claim exists.

## Acceptance checklist

| ID | Requirement | Status | Evidence / remaining work |
|---|---|---|---|
| A | All 12 training archives verified | PASS | Final independent manifest: 12/12 EXTRACTED, publisher size/SHA, ZIP CRC, COCO content, and safe extraction verified. |
| B | All archives safely extracted | PASS | 12 station trees with extracted-file SHA-256 sidecars. |
| C | All twelve annotations audited | PASS | 5,266 images / 1,578,541 instances. Full topology, coordinate, rasterized area/bbox audit reports zero issues. |
| D | Dataset compatibility confirmed | PASS | Official one-class `pv_panel` COCO data; IDs/references/counts/dimensions validated. |
| E | Polygon geometry preserved | PASS (source and pilot) | Source polygons unchanged; all 171 pilot source objects were retained with zero inverse-transform difference and zero raster area/bbox mismatches. Full crop output still needs audit. |
| F | Crop preparation validated | PARTIAL | Pilot and station 009 crop geometry/file/lineage audits pass. Station 010 crop generation completed and its independent audit is running; station 012 generation is active, with remaining stations and global audit pending. |
| G | Station-disjoint validation created | PASS (provisional) | Versioned manifest assigns fit 009/018 and validation 033. Validation site had prior box-detector threshold exploration, which is documented. |
| H | No test contamination | PASS | Training-only source and output roots used. The nine official test stations were not read, hashed, cropped, or used. |
| I | Training dataset manifest generated | PASS for source; PARTIAL for crops | Final 12-station source manifest is external. Crop lineage manifest must be generated after full crop audit. |
| J | Linux/CUDA setup verified | BLOCKED | Host is Windows CPU-only (Intel i5-13500H, Iris Xe; PyTorch 2.11.0+cpu; CUDA false; no `nvidia-smi`/`nvcc`). No GPU was provisioned. |
| K | Official training command prepared | PASS | Exact command, config, initialization provenance, output/checkpoint validation, and evaluation procedure are documented in `phase8_gpu_training_handoff.md`; it was not run. |
| L | Training handoff ready | PARTIAL | Source data, official environment setup and command prepared. Full crop audit and compatible Linux CUDA/MMCV host remain prerequisites. |

## Evidence locations

- Station archive and extracted file manifest: `D:\SolarInspectTraining\reports\phase8_training_station_manifest_final.json`.
- Full COCO geometry audit: `D:\SolarInspectTraining\reports\phase8_mask_geometry_audit_12_of_12.json`.
- Full decode/hash/duplicate audit: `D:\SolarInspectTraining\reports\phase8_image_audit_12_of_12.json`.
- Pilot crop geometry audit and visual contact sheet: `D:\SolarInspectTraining\reports\phase8_crop_geometry_audit_pilot_009.json` and `D:\SolarInspectTraining\reports\phase8_gt_crop_overlay_pilot_009.png`.
- Current full-run log: `D:\SolarInspectTraining\reports\phase8_full_crop_run.log`.
- Crop output: `D:\SolarInspectData\phase8_2026-12-02\official_crops_v1` (in progress; do not use for training before complete audit).

After the crop loop exits successfully, audit the crop COCO files and lineage for all stations, hash all crop outputs, generate ground-truth overlays across edge/empty/multipart examples, then update the crop and dataset manifests. Training still requires compatible Linux/CUDA, MMDetection 3.2.0, MMCV 2.1.0 with compiled operators, MMEngine 0.10.7, and visible GPUs. No training or model evaluation was performed.
