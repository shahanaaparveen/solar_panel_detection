# Solar Inspect dataset quality report

**Audit date:** 2026-12-01  
**Status:** The RGB panel box pilot has diagnostic evidence on station 024 (F1 0.6112, below the 0.80 target); station 024 has been inspected and is excluded from the fresh final test. The final nine official test stations are not yet evaluated. This is not a readiness claim. RGB defect and thermal defect roles remain blocked by suitable labelled assets/checkpoints.

## PVIS-10K RGB panel detection subset

Source: [PVIS-10K v1.0.0 Zenodo record](https://doi.org/10.5281/zenodo.23886365) and [publisher repository](https://github.com/plzhang1998/PVDataset). The publisher declares CC BY 4.0. Source archives, prepared images and labels are stored outside the repository under `D:\SolarInspectData\phase3_2026-11-30`.

| Partition | Publisher station(s) | Image count | COCO box count | Purpose |
| --- | --- | ---: | ---: | --- |
| Train | Ningbo 009, 018 | 282 | 51,406 | Model fitting |
| Validation | Ningbo 033 | 142 | 18,675 | Project-held-out tuning; source publisher partition is train |
| Diagnostic only | Ningbo 024 | 84 | 20,766 | Previously evaluated and visually inspected; exclude from the fresh final test |

Publisher archive SHA-256 values were checked against its `SHA256SUMS.txt` before conversion. ZIP CRC checks passed. The converter validates the single category `pv_panel`, image associations, positive boxes and frame bounds, and records each station as a group. It converts the publisher's COCO boxes to one-class YOLO labels (`pv_panel` → class 0) without inventing labels from polygons. All station groups are disjoint. The test split was not passed to the training command. Source RGB JPEGs are high resolution (for example, 5280×3956); the selected pilot checkpoint was trained at 896 input pixels. The 84-image test subset is limited and is not a broad geographic generalization study.

Prepared counts and exact archive hashes are in the external `prepared/pvis10k_pilot_v2/preparation_report.json`; image-to-source station provenance is in `provenance.csv`; split groups are in `split_manifest.json`. The YOLO-label audit at `prepared/pvis10k_pilot_v2/audit_report.json` passed: 508 RGB images decoded, all at 5280×3956; label counts match 51,406 / 18,675 / 20,766; no malformed or out-of-range boxes, no duplicate content hashes, and no cross-split group overlap. A separate source COCO audit found no malformed geometry in four archives, but 4.01%–11.38% of instances per station have a bbox edge differing from the polygon envelope by more than 1 px. The pilot conversion discards polygons, so it is box-only and cannot establish instance-segmentation quality. See [Phase 4 annotation audit](pvis10k_annotation_audit.md).

## Other acquired sources and suitability

| Dataset | Audited facts | Role decision |
| --- | --- | --- |
| [Thermal PV Panel Detection, Zenodo 16420123](https://zenodo.org/records/16420123), CC BY 4.0 | 353 640×512 RGB-encoded rendered thermal JPEGs, 26,678 class-0 panel boxes. Train has 235 images/18,487 boxes; two train images lack label files; validation 83/5,828; test 35/2,363. | Suitable only for a separate thermal-view panel detector. It does not represent visible RGB panel detection or defect detection. Missing labels are unresolved and cannot be treated as empty negatives. |
| [Mendeley UAV hotspot v3](https://data.mendeley.com/datasets/zn4gr8vyx3/3), CC BY 4.0 | Full 4,184,610,545-byte `hotspot_dataset_yolo.zip` SHA-256 matches publisher value `5bd5543ad169c6d209f4e755b37dfea3878a60ba2e76ae5a46789e7975cf26e0`; ZIP CRC passed. All 5,000 images decoded as 640×640 (4,931 RGBA, 69 RGB); exact duplicate hashes 0. Train/valid/test contain 4,000/500/500 images from 40/5/5 source groups, with no group overlap. No label files, `data.yaml`, class map or annotation manifest are included. Author artifacts have training curves, args and CSV but no checkpoint or labels. | Not usable for detector training as delivered; no verified localization labels or declared class mapping. Rendered thermal imagery is not radiometric. Keep excluded unless the publisher supplies the missing annotation contract and lineage. Full audit: `D:\SolarInspectData\phase3_2026-11-30\mendeley_uav_hotspot_v3\hotspot_dataset_yolo_audit.json`. |
| [PVMD v1](https://data.mendeley.com/datasets/5ssmfpgrpc/1), CC BY 4.0 | 1,000 rendered thermal JPEGs organized by hotspot/crack/shading image-level folders; no object boxes. Only 198 unique image hashes across 1,000 files, severe duplication; 999 RGB-encoded palette images and one grayscale image. | Not suitable for detector training. Excluded from classification training until duplicate groups and original-image lineage are resolved; never split exact duplicates across partitions. |
| [RaptorMaps InfraredSolarModules](https://github.com/RaptorMaps/InfraredSolarModules), MIT repository license | 20,000 module crops at 24×40 pixels with image-level anomaly classes in JSON (12 categories). Exact counts are recorded from downloaded metadata; several differ slightly from the repository's summary table. | Image-level classification only. Too small and low-resolution for object detection; not relabelled into boxes. |
| [DTU PV plant drone IRT](https://doi.org/10.11583/DTU.29665346.v1), CC BY 4.0 per DataCite | Radiometric `.raw` float32 frames (363×605) with visualization PNGs and related electrical/visible-light files; 640 acquisitions from one plant and 43 deliberately degraded modules. No compatible detector box annotations established. | Candidate for a separate radiometric anomaly study, not an RGB detector. Not downloaded in this pass. |
| [Aerial Solar Panels Roboflow v1](https://universe.roboflow.com/satellitedata/aerial-solar-panels-en8vq) | 53 drone images and 267 polygon annotations described on the project page. A clear reuse license could not be established; export endpoint returned 403. | Not downloaded or used pending license and annotation-contract confirmation. |
| [PVEL-AD](https://github.com/binyisu/PVEL-AD) | NIR electroluminescence imagery with defect boxes; access requires a request and institutional email. Modality differs from RGB drone inspection. | Not acquired. Not an RGB substitute; access and scope are separate. |

The repository's pre-existing upload fixtures remain excluded from training: they are small, heavily duplicated and unlabeled. No dataset from another vision project was reused.

## Open quality checks

- Resolve the two unlabeled Zenodo thermal-panel training images with the publisher before any thermal-panel training.
- Acquire compatible, licensed, independently grouped RGB and thermal **defect box** labels before defect-detector training.
