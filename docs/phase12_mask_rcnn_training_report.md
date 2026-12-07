# Phase 12 Mask R-CNN training report

**Run status: NOT STARTED.** No genuine Mask R-CNN training was executed. This report deliberately contains no epoch metrics, duration, checkpoint path or claimed training result.

| Required input / output | Phase 12 state |
|---|---|
| Certified twelve-station dataset | BLOCKED; station 012 active, nine stations queued; only 009/010 certified |
| Dataset release ID/hash | Not available; final release not created |
| Master lineage hash | Not available; manifest not created |
| Training split | Frozen source split exists; crop-level inheritance pending |
| Official config | Present at upstream revision `dcc12f74240eedfca02ce928e36467e36540873a`; SHA-256 `3776a1b9f889841a3edac452eb601e94cc3455633a65dac5495cfef69edd9238` |
| Pretrained initialization | Verified ResNet-50 ImageNet-1K V1; SHA-256 `0676ba61b6795bbe1773cffd859882e5e297624d384b6993f7c9e683e722fb8a` |
| Compatible GPU/framework runtime | BLOCKED; no NVIDIA GPU, CUDA, MMDetection or MMCV on current host |
| Training command / work directory | Not executed / not created |
| Epoch logs / trained checkpoint / checkpoint hash | None |

The prepared official wrapper requires two CUDA GPUs and crop directories for all twelve stations. This machine fails that preflight and the station outputs are incomplete. No CPU-scale training was attempted. The checkpoint manifest separately records the initializer and `NO_TRAINED_CHECKPOINT` state.
