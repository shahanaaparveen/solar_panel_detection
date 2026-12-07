#!/usr/bin/env bash
set -u
python --version
python -c 'import torch; print("torch", torch.__version__, "cuda_available", torch.cuda.is_available(), "devices", torch.cuda.device_count())'
command -v nvidia-smi >/dev/null && nvidia-smi || echo "No NVIDIA GPU utility found; do not launch full-scale training."
command -v nvcc >/dev/null && nvcc --version || echo "No CUDA compiler found; do not launch MMCV CUDA build."
echo "CPU audit only. Do not run train_official.sh on a CPU-only host."
