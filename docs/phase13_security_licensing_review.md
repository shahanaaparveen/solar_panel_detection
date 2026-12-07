# Phase 13 security and licensing review

## Artifact and upload controls

The MMDetection adapter resolves config and checkpoint paths and requires both to stay under the configured model-artifact directory. It verifies checkpoint and config SHA-256 against the sidecar, exact panel role/framework/architecture/class mapping, and `training_status=final_fit`; user-upload fields cannot choose the model manifest or framework. The web upload path remains the existing validated application path with configured size/count limits. Playwright uploads exercised the application route. Do not allow uploads to write into `backend/models`.

The sidecar is self-asserted metadata and is not proof of independent training or evaluation; production onboarding must verify the training-run manifest and hashes from a trusted release process. Test fixtures were only used by tests and were not registered as deployable model artifacts. Inference errors are reduced to exception type at MMDetection initialization; config and checkpoint contents are not returned.

## Licensing inventory

- PVIS-10K dataset record states CC BY 4.0. Retain attribution and review dataset-specific terms before redistribution or commercial use: [Zenodo record](https://zenodo.org/records/23886365).
- MMDetection source license is Apache-2.0: [upstream license](https://github.com/open-mmlab/mmdetection/blob/main/LICENSE).
- MMCV repository describes Apache-2.0 but flags certain operations with separate licenses; review `LICENSES.md` for the exact build: [MMCV license notes](https://github.com/open-mmlab/mmcv#license).
- PyTorch uses a BSD-style license but its distribution includes third-party notices: [PyTorch repository](https://github.com/pytorch/pytorch).
- TorchVision code is BSD-3-Clause, but upstream explicitly warns pretrained model weights may have dataset-derived terms. Review the actual ResNet-50/ImageNet initializer terms before redistribution: [TorchVision model-weight guidance](https://github.com/pytorch/vision/blob/main/docs/source/models.rst), [TorchVision license](https://github.com/pytorch/vision/blob/main/LICENSE).
- Existing Ultralytics dependency offers AGPL-3.0 and enterprise licensing; the repository currently has no root `LICENSE` file. This is an unresolved deployment decision for proprietary/network service use: [Ultralytics license options](https://github.com/ultralytics/ultralytics#license).

No legal conclusion is made about combined-work obligations, dataset image rights or commercial deployment. Obtain qualified review before shipping proprietary service code or redistributing weights/data.
