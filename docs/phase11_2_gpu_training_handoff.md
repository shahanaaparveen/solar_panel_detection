# Phase 11.2 GPU training handoff

## Execution status

The current Windows host is CPU-only: the separate training venv reports PyTorch `2.11.0+cpu`, `torch.version.cuda=None`, `torch.cuda.is_available()=False`, and device count 0. `nvidia-smi` is unavailable. No paid machine was provisioned. No Mask R-CNN training, model inference, trained checkpoint, predictions or accuracy metrics exist. Full training is **BLOCKED** until data certification and compatible Linux/NVIDIA hardware are available.

## Reproducibility inputs

- Official code revision: `dcc12f74240eedfca02ce928e36467e36540873a`.
- Upstream Mask R-CNN config SHA-256: `3776a1b9f889841a3edac452eb601e94cc3455633a65dac5495cfef69edd9238`.
- Source split manifest SHA-256: `3a9d81aec274132226651c5a31141ffe627bbb9f553f3a8671c9de88cfe65c87`.
- Hash-enriched source manifest SHA-256: `f57c6965e0d791571672969c7cd6c62f0d3b231168c09cd0723fa4195e0ce47e`.
- Official ResNet-50 ImageNet initialization exists externally at `D:\SolarInspectTraining\checkpoints\resnet50-0676ba61.pth`; SHA-256 `0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a`. This is backbone initialization, not a trained Solar Inspect checkpoint.
- Dataset release ID/hash: not assigned; all twelve crop audits have not passed.
- Solar Inspect source HEAD: `1340c911830728ae666759b69bed558ca151b573`; working tree is dirty and preserved. Record the listed handoff-script hashes before execution rather than treating this base commit as the full training code revision.
- Handoff SHA-256: `prepare_official_config.py` `6e075bb456b62d4f6dd5bd465dcc1fb3a04481803b0947dae116a7ee492cf2c9`; `verify_gpu.py` `b37b1327aadb3462e1acce0ec4a633fcd3d9f9d8af8d7c15551c9083d55f5002`; `train_official.sh` `9335fbd9f105a332cdea24a17d33e7025101ac514df4f64ff08e3d9ce86b55a4`; `Dockerfile` `12d83fb3a4d5fcc8c4e075c333c836f6582c175efd150c889fe314896fe157cf`; direct version pin file `requirements-upstream-core.lock` `beaeada2d0572579aff84378e11fb13962f25038f462f9946bd47d6267ad505f`.

Scaffold: `backend/training/linux_cuda/`. `verify_gpu.py` checks CUDA count, MMCV ops, MMEngine/MMCV/MMDetection imports and (with `--require-dataset`) all twelve crop trees. The derived config helper records config hashes, validates all train paths, pins the verified ResNet-50 file hash, and disables test/validation data access. Compose passes `TRAIN_OUTPUT_DIR`; the training script requires a fresh output under `/outputs`. Compose syntax was checked with `docker compose ... config --quiet`; the command exited 0. A focused unit test exercises the config transformation with a mocked MMEngine API. The container image, framework imports, data loader and derived config have not been runtime-validated. Direct version pins are not a fully resolved transitive lock. Resolve/test the CUDA toolkit vs PyTorch build pair first.

## Command after all data gates pass

On a compatible Linux NVIDIA host with external `.env` mounts for verified `PVIS_DATA_ROOT`, pinned `PVDATASET_ROOT`, read-only `CHECKPOINT_ROOT`, writable `OUTPUT_ROOT`, and a fresh `TRAIN_OUTPUT_DIR`:

```bash
cd backend/training/linux_cuda
docker compose build
docker compose run --rm pvis-segmentation gpu-check --minimum-gpus 2 --require-dataset
docker compose run --rm pvis-segmentation train-mask-rcnn
```

Training requires two GPUs under the current wrapper. The wrapper uses the official config-derived recipe and output directory, not an existing model. Capture actual package versions, hardware, config manifest, training logs, epoch_10 checkpoint SHA-256, and independent validation metrics. Final-nine scoring and Solar Inspect integration remain blocked until a genuine trained checkpoint and reviewed test evaluator exist.
