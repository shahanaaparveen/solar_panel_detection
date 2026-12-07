param(
    [switch]$SetupOnly,
    [string]$SourceDir = "..\pvis10k_raw",
    [string]$WorkDir = "..\pvis10k_work",
    [string]$Model = "yolo11s.pt",
    [int]$ImgSz = 1024,
    [int]$Batch = 8,
    [int]$Epochs = 60,
    [int]$MaxDet = 1500
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$BackendDir = Join-Path $RepoRoot "backend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

Write-Host "Repo root: $RepoRoot" -ForegroundColor Cyan

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating backend\.venv..." -ForegroundColor Yellow
    python -m venv (Join-Path $BackendDir ".venv")
}

Write-Host "Installing PyTorch (CUDA 12.8 for RTX 50-series) and backend requirements..." -ForegroundColor Yellow
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
& $VenvPython -m pip install -r (Join-Path $BackendDir "requirements.txt")

Write-Host "Verifying CUDA GPU..." -ForegroundColor Yellow
& $VenvPython -c "import torch; print('CUDA available:', torch.cuda.is_available()); print('Device:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU')"

if ($SetupOnly) {
    Write-Host "Setup complete. Download PVIS-10K and re-run without -SetupOnly." -ForegroundColor Green
    exit 0
}

$ResolvedSource = (Resolve-Path $SourceDir).Path
$PreparedDir = Join-Path $WorkDir "pvis10k_full"
$RunsDir = Join-Path $WorkDir "runs"
$ReportsDir = Join-Path $WorkDir "reports"
$RunName = "pvis10k_$($Model -replace '\.pt$','')_$ImgSz"

$env:PYTHONPATH = "$RepoRoot;$BackendDir"

if (-not (Test-Path (Join-Path $PreparedDir "data.yaml"))) {
    Write-Host "Preparing 11-station PVIS-10K dataset..." -ForegroundColor Yellow
    & $VenvPython -m backend.training.prepare_pvis10k `
        --source $ResolvedSource `
        --output $PreparedDir `
        --all-train-stations
} else {
    Write-Host "Using existing prepared dataset at $PreparedDir" -ForegroundColor Green
}

Write-Host "Starting GPU training ($Model, imgsz=$ImgSz, batch=$Batch, epochs=$Epochs, max_det=$MaxDet)..." -ForegroundColor Yellow
& $VenvPython -m backend.training.train_panel_detection `
    --data (Join-Path $PreparedDir "data.yaml") `
    --split-manifest (Join-Path $PreparedDir "split_manifest.json") `
    --pretrained $Model `
    --imgsz $ImgSz `
    --batch $Batch `
    --epochs $Epochs `
    --max-det $MaxDet `
    --device 0 `
    --project $RunsDir `
    --name $RunName

$BestPt = Join-Path $RunsDir "$RunName\weights\best.pt"
$ValReport = Join-Path $ReportsDir "${RunName}_val.json"

Write-Host "Evaluating on held-out validation station (033)..." -ForegroundColor Yellow
& $VenvPython -m backend.training.evaluate_pvis10k `
    --checkpoint $BestPt `
    --dataset $PreparedDir `
    --split val `
    --imgsz $ImgSz `
    --batch 4 `
    --device 0 `
    --max-det $MaxDet `
    --output $ValReport

Write-Host "Done! Best checkpoint: $BestPt" -ForegroundColor Green
Write-Host "Validation report: $ValReport" -ForegroundColor Green
Write-Host "To deploy to the app, copy best.pt to backend\models\panel_detection.pt" -ForegroundColor Cyan
