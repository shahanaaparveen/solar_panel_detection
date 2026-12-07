# RTX 5050 Training Setup Guide

Follow these steps on the Windows laptop with the **NVIDIA RTX 5050**:

## 1. Clone and Set Up Python + CUDA 12.8

```powershell
git clone <YOUR_GITHUB_REPO_URL>
cd solar_panel_detection
.\backend\training\run_rtx5050_training.ps1 -SetupOnly
```

Verify the output prints `CUDA available: True` and `Device: NVIDIA GeForce RTX 5050`.

*(Optional: verify the backend tests pass:)*

```powershell
$env:PYTHONPATH = '.;backend'
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

## 2. Download PVIS-10K v1.0.0

Download the official training archives (`PVDataset_train_009.zip`, `010`, `012`, `016`, `017`, `018`, `019`, `020`, `021`, `029`, `033`, `034`, plus `PVDataset_test_024.zip` and `SHA256SUMS.txt`) from Zenodo:
- **Zenodo DOI**: `10.5281/zenodo.23886365` (`https://zenodo.org/records/23886365`)
- Place them in a folder outside the repo (e.g., `..\pvis10k_raw`).

## 3. Train & Validate

```powershell
.\backend\training\run_rtx5050_training.ps1 -SourceDir ..\pvis10k_raw -WorkDir ..\pvis10k_work
```

- **Default run**: `yolo11s.pt`, `imgsz=1024`, `batch=8`, `epochs=60`, `max_det=1500` (~2–4 hours on RTX 5050).
- **Higher capacity (if you have more time)**: pass `-Model yolo11m.pt -Batch 4`.
- If you hit an Out-Of-Memory error on 8 GB VRAM, pass `-Batch 4`.

## 4. Deploy Trained Weights

Copy the generated `best.pt` from `..\pvis10k_work\runs\...\weights\best.pt` to `backend\models\panel_detection.pt` (ignored by Git).
