# Phase 12 training environment

## Actual host

Observed 2026-12-04: Windows 11 Home Single Language build 26300; Intel Core i5-13500H; 15.73 GB physical RAM with about 3.13 GB free in the hardware snapshot; Intel Iris Xe only. `nvidia-smi` is unavailable. `D:\SolarInspectTraining\venv` reports PyTorch 2.11.0+cpu, `torch.version.cuda=None`, `torch.cuda.is_available()==False`, and zero CUDA devices. MMEngine, MMCV and MMDetection are absent from this venv. Full CPU training was not attempted.

## Prepared, separate Linux/CUDA environment

The working tree contains `backend/training/linux_cuda/Dockerfile`, `docker-compose.yml`, a core dependency pin file and GPU/config/train/evaluation scripts. It does not install model dependencies into FastAPI's environment. Intended reference versions follow the upstream PVIS-10K supervised setup: Python 3.9.23, PyTorch 2.8.0+cu128, torchvision 0.23.0+cu128, MMEngine 0.10.7, MMDetection 3.2.0, MMCV 2.1.0 built with compiled ops, CUDA Toolkit 12.6. The Dockerfile builds MMCV from source against that toolchain and the cu128 PyTorch wheel; compatibility remains unverified until build, operator and GPU tests run on a suitable Linux/NVIDIA host. The lock file pins direct core packages only, not the full dependency graph.

Official [SETUP](https://github.com/plzhang1998/PVDataset/blob/main/docs/SETUP.md) describes the publisher-recorded software/GPU environment and explicitly distinguishes system CUDA 12.6 from the PyTorch cu128 build. Official [BENCHMARK](https://github.com/plzhang1998/PVDataset/blob/main/docs/BENCHMARK.md) records the two-GPU, 10-epoch fixed final fit. These are reference settings, not a successful validation of this scaffold.

## Configuration and artifacts

- Upstream checkout revision: `dcc12f74240eedfca02ce928e36467e36540873a`.
- Target `mask-rcnn_r50_fpn_1x_pv_panel.py` SHA-256: `3776a1b9f889841a3edac452eb601e94cc3455633a65dac5495cfef69edd9238`.
- ResNet-50 ImageNet-1K V1 initialization: 102,530,333 bytes; SHA-256 `0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a`. It is a backbone initializer, not a trained Solar Inspect model.
- No trained Mask R-CNN checkpoint or run `.pth` exists.

The upstream config uses Mask R-CNN / ResNet-50 / FPN, RPN, bbox ROI head and FCN mask head, one `pv_panel` class, 512×512 crops, SGD `lr=0.02`, momentum 0.9, weight decay 0.0001, 8 images/GPU, a 10-epoch schedule with milestones 6/8, and the original pretrained initialization. It sets `load_from=None`, `resume=False`; the final fit combines all 12 training stations and does not run validation. Do not describe that all-station fit as an isolated validation experiment.

No Docker CUDA image build, GPU preflight, MMCV operator test, MMDetection runtime import or one-image inference smoke test was run on this CPU host. No paid compute was provisioned.
