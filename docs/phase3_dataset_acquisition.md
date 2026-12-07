# Phase 3 public dataset acquisition and audit

**Audit date:** 2026-12-01  
**Evidence root:** `D:\SolarInspectData\phase3_2026-11-30` (outside Git; public datasets are not committed)

## Acquisition decisions

| Source | Version / license | Local status | Training decision |
| --- | --- | --- | --- |
| [PVIS-10K](https://doi.org/10.5281/zenodo.23886365) | v1.0.0, CC BY 4.0 | Phase 3 acquired four archives; in Phase 4, official test archives 004/005/006/013/022/028/030/031/032 are downloading to a separate external folder and require SHA-256/CRC verification | RGB panel detection pilot only. Train 009/018, validation 033, station 024 is diagnostic only. The fresh final test is the other nine official test stations and is not yet complete. |
| [Thermal PV Panel Detection](https://zenodo.org/records/16420123) | v1, CC BY 4.0 | Downloaded/extracted; archive MD5 `c7c8b85ed4dbe6d7422e45b1776d3fa7` verified | Thermal-view panel detection only. Two missing train label files block training pending clarification. |
| [Mendeley UAV hotspot v3](https://data.mendeley.com/datasets/zn4gr8vyx3/3) | v3, CC BY 4.0 | Raw sample SHA-256 `6c7e86a5…f3e86a7`, artifact SHA-256 `82756078…b0aaf6`, and main 4,184,610,545-byte archive SHA-256 `5bd5543ad169c6d209f4e755b37dfea3878a60ba2e76ae5a46789e7975cf26e0` verified. ZIP CRC and full image decode passed: 5,000 640×640 PNGs; zero exact duplicates; split sample IDs are disjoint (train 40, valid 5, test 5). Main archive contains no labels, `data.yaml`, class mapping or annotation manifest. | Not usable as delivered for object detection; no verifiable localization annotations. Do not use author-reported metrics as Solar Inspect results. Full report: `D:\SolarInspectData\phase3_2026-11-30\mendeley_uav_hotspot_v3\hotspot_dataset_yolo_audit.json`. |
| [PVMD](https://data.mendeley.com/datasets/5ssmfpgrpc/1) | v1, CC BY 4.0 | Archive SHA-256 `484ade84…84ae69` verified; extracted 1,000 files, 198 unique SHA-256 values | Excluded pending duplicate lineage; only image-level classes, not detection boxes. |
| [InfraredSolarModules](https://github.com/RaptorMaps/InfraredSolarModules) | Repository MIT | Downloaded/extracted; 20,000 image-level records; metadata counts audited | Module classification only; 24×40 thermal crops and no object boxes. |
| [DTU drone IRT](https://doi.org/10.11583/DTU.29665346.v1) | CC BY 4.0 per DataCite | Metadata/research audited; direct asset not acquired | Radiometric anomaly research candidate, not detector labels. |
| [Aerial Solar Panels v1](https://universe.roboflow.com/satellitedata/aerial-solar-panels-en8vq) | License not established | Not downloaded; export blocked (403) | Excluded pending reuse rights and export access. |
| [PVEL-AD](https://github.com/binyisu/PVEL-AD) | Request-controlled | No request submitted; NIR EL modality | Not an RGB dataset; access requires author process. |

## Reproduce PVIS subset preparation

PowerShell commands from repository root (the output folder must be new or empty):

```powershell
$py = 'C:\Users\kavin\AppData\Roaming\uv\python\cpython-3.11.15-windows-x86_64-none\python.exe'
$src = 'D:\SolarInspectData\phase3_2026-11-30\pvis_10k_v1'
$out = 'D:\SolarInspectData\phase3_2026-11-30\prepared\pvis10k_pilot_v2'
& $py backend\training\prepare_pvis10k.py --source $src --output $out
```

The script validates each archive SHA-256 against the publisher manifest, ZIP CRCs, category identity, annotation-to-image references and box geometry. It writes `data.yaml`, the non-overlapping station `split_manifest.json`, `provenance.csv` and `preparation_report.json`. It does not use test data during training.

## Mendeley hotspot archive audit

The publisher's public download requires `version=3`; the returned S3 object supports byte ranges. The original partial transfer was preserved, completed as disjoint byte ranges, reassembled in order, then checked against the publisher's expected size and SHA-256. ZIP CRC passed. All 5,000 PNGs decoded as 640×640 (4,931 RGBA, 69 RGB), with no exact duplicate file hashes and no source-sample group overlap across splits. The main archive contains no `labels/` files, YAML, class map or annotation manifest. Its name and author training plots do not establish that the images have usable box annotations. The 50-image raw-sample ZIP and training-artifacts ZIP contain no complete object-detection label set or checkpoint. Do not train from this release without a publisher-supplied annotation contract. See the external machine-readable audit at `D:\SolarInspectData\phase3_2026-11-30\mendeley_uav_hotspot_v3\hotspot_dataset_yolo_audit.json`.

Recheck the downloaded main ZIP from PowerShell:

```powershell
$archive = 'D:\SolarInspectData\phase3_2026-11-30\mendeley_uav_hotspot_v3\hotspot_dataset_yolo.zip'
Get-FileHash $archive -Algorithm SHA256
& 'D:\SolarInspectTraining\venv\Scripts\python.exe' -m zipfile -t $archive
```

## Release policy

All external data stays outside the repository. Preserve publisher attribution and the CC BY 4.0 terms for derivatives. Keep each acquisition immutable and keep train/validation/test groups disjoint. Record exact source archive hashes, software environment, dataset subset, checkpoint hash and evaluation threshold. A model role stays unavailable until a compatible checkpoint, manifest, smoke test and independent labelled evaluation pass. Dataset-provided performance plots are not Solar Inspect model results.

The training pilot uses Ultralytics YOLO11. Ultralytics states that its code, models and fine-tuned weights are AGPL-3.0 by default and that proprietary deployment requires an Enterprise license; see the [official license terms](https://www.ultralytics.com/license). The repository has no root project license file, so the pilot checkpoint is for evaluation only. Deployment or redistribution requires an explicit compatible licensing decision before release.
