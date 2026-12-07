# PVIS-10K annotation and conversion audit

**Audit date:** 2026-12-01  
**Dataset:** [PVIS-10K v1.0.0](https://doi.org/10.5281/zenodo.23886365), CC BY 4.0  
**Source root:** `D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1` (external to Git)  
**Audit tool:** `backend/training/audit_pvis10k_annotations.py`

## Contract observed in the publisher data

- One category: `pv_panel`, publisher category ID 1. It denotes an individual physical PV component under the dataset's annotation protocol; it should not be silently interpreted as a roof-level solar installation or a cell-level defect.
- Image dimensions in the inspected station files are 5280 × 3956. Image coordinates start at the upper-left.
- Each annotation provides a COCO `bbox` `[x, y, width, height]`, a polygon `segmentation`, `area`, and `iscrowd`. Coordinates in polygon data are fractional pixel coordinates.
- The inspected archives encode polygons as one COCO polygon fragment per instance. This must be checked again across every downloaded archive; consumers should still accept multiple fragments per COCO instance.
- Some polygons touch image edges. Clipping at the image boundary is part of the source geometry and must not be expanded beyond the image.
- Images with no instances are valid negative images. They must retain empty label files in detection conversions.

## Reproducible audit

```powershell
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' `
  backend\training\audit_pvis10k_annotations.py `
  --source 'D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1' `
  --archives PVDataset_train_009.zip PVDataset_train_018.zip PVDataset_train_033.zip PVDataset_test_024.zip `
  --output 'D:\SolarInspectTraining\reports\pvis10k_annotation_audit_phase4_initial.json'
```

The tool verifies publisher SHA-256, ZIP CRC, category identity, annotation references, coordinate finiteness, bounds and polygon/bbox envelope differences. It reads source ZIPs without extracting or rewriting them. The JSON output is outside the repository.

## Findings from the four locally available station archives

| Archive | Images | Instances | Malformed geometry | Bbox/polygon max-edge delta > 1 px |
|---|---:|---:|---:|---:|
| train 009 | 58 | 16,697 | 0 | 670 (4.01%) |
| train 018 | 224 | 34,709 | 0 | 3,951 (11.38%) |
| train 033 | 142 | 18,675 | 0 | 823 (4.41%) |
| test 024, diagnostic only | 84 | 20,766 | 0 | 876 (4.22%) |

Across those archives, median maximum edge disagreement is 0.45–0.48 px. The 95th percentile is at most 1.28 px, while the largest outliers range from 6.57 to 26.69 px. The largest discrepancies are concentrated on objects clipped by image edges and thin border annotations; examples and their source notes are preserved in the machine-readable report. These differences are not automatically considered publisher errors, but they make the source bbox an imperfect proxy for mask geometry.

## Conversion decision

The existing `prepare_pvis10k.py` conversion uses the publisher bbox and correctly maps the single class to YOLO class 0, but it discards the source polygon. Thus the existing YOLO pilot is a **bounding-box detector**, not an instance segmentation experiment. It cannot establish mask quality, panel outline accuracy, or a segmentation model comparison. Keep the original `instances.json` files for all segmentation experiments and compare polygon rasterization visually before deriving masks. Do not silently replace the existing prepared dataset; create a versioned output directory for any corrected conversion.

The current audited input is only four stations. Audit completion across all ten publisher test stations is pending the nine remaining archives downloaded for Phase 4 and a full publisher-manifest verification. Test station 024 is already diagnostic and is excluded from the fresh final test.
