# Model framework and asset license decision

This is a technical inventory, not legal advice or a deployment approval.

| Asset | Source/license evidence | Release implication |
|---|---|---|
| PVIS-10K v1.0.0 | Publisher release identifies CC BY 4.0 | Preserve attribution and license for source and derivatives; keep source archive provenance. |
| PVDataset tools/configs | Official repository is Apache-2.0 | Retain upstream notices when copying or modifying code. |
| MMDetection / MMEngine / MMCV | OpenMMLab project licenses are Apache-2.0; verify exact installed versions and bundled third-party components before distribution | No local installation or resulting benchmark artifact exists yet. |
| Ultralytics YOLO11 pilot | Ultralytics states AGPL-3.0 by default, with Enterprise licensing for proprietary deployment | Existing checkpoint is research/evaluation only until the project owner decides a compatible deployment license. |
| Torchvision ResNet initialization in official configs | Config references `torchvision://resnet50`; exact downloaded weight artifact/hash and license provenance were not captured locally | Resolve and record exact weights before benchmark distribution. |
| SAM 3 | Separate upstream repository and model license; checkpoint access is a distinct step | Not downloaded or evaluated. No license decision is made for production. |

Sources: [PVDataset](https://github.com/plzhang1998/PVDataset), [MMDetection](https://github.com/open-mmlab/mmdetection), [Ultralytics license terms](https://www.ultralytics.com/license), [SAM 3](https://github.com/facebookresearch/sam3), [PVIS-10K DOI](https://doi.org/10.5281/zenodo.23886365). Verify current license files for the exact revisions and artifacts actually shipped.

No production model role or checkpoint is approved by this report. The three production roles remain `MODEL_UNAVAILABLE` pending compatible assets, smoke tests, license decision and independent labeled evaluation.
