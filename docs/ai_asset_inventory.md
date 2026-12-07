# Solar Inspect AI asset inventory

**Inspected:** 2026-11-30 (local machine, Asia/Kolkata)  
**Repository:** `D:\Solar_Panel_Detection`, branch `feature/solar-inspect-release-integration`, HEAD `1340c91`  
**Scope:** Solar Inspect checkout, user Downloads/Documents/OneDrive, and non-system project paths on `C:\Users\kavin` and `D:\`. System-protected `D:\WindowsApps` and `D:\System Volume Information` denied directory listing and were excluded. No matching Solar Inspect assets were found in the searched accessible project/data locations.

## Solar Inspect role assets

| Role / item | State | Path / evidence | Conclusion |
| --- | --- | --- | --- |
| Panel detector checkpoint | MISSING | Configured default `backend/models/panel_detection.pt`; file absent | Cannot load or benchmark. |
| Panel detector manifest | MISSING | Sibling `backend/models/panel_detection.json`; absent | No role/class/preprocessing evidence. |
| RGB defect checkpoint | MISSING | Configured default `backend/models/rgb_defects.pt`; file absent | Cannot load or benchmark. |
| RGB defect manifest | MISSING | Sibling `backend/models/rgb_defects.json`; absent | No role/class/preprocessing evidence. |
| Thermal defect checkpoint | MISSING | Configured default `backend/models/thermal_defects.pt`; file absent | Cannot load or verify the manifest's checkpoint hash. |
| Thermal metadata | AVAILABLE_BUT_UNVERIFIED | `backend/models/thermal_defects.json`; SHA-256 `98FA77D119202F2154FD8AF53E046630242810CB9D640A37F39AF9944411B279` | Metadata says YOLO26s, one `hotspot` class and records metric numbers, but explicitly lists guessed fields. No checkpoint or source evaluation artifacts were found. Not a verified registry entry. |
| Solar YOLO datasets / labels | MISSING | No solar `data.yaml`, `dataset.yaml`, group split manifest, or solar label tree found in the search scope | No training or independent evaluation can run. |
| Solar test imagery / annotations | MISSING | `backend/uploads` is empty. The repository-root `uploads/` contains 99 PNG files (all 64×48 RGB, only five unique SHA-256 hashes); E2E fixtures are two software-only PNG files without labels. | Repeated tiny upload/test artifacts are not a representative or labeled inspection set. |

The thermal JSON currently contains claimed values: validation P=.459/R=.288/AP50=.294/AP50:95=.087 and test P=.307/R=.452/AP50=.264/AP50:95=.072. They are recorded here only as **unverified manifest claims**, not measured results. The test-set size, exact image/label files, evaluation command/output, split provenance, and artifact identity could not be independently reproduced. The JSON itself marks other fields as guessed and the checkpoint is absent.

## Other discovered model-like files (not Solar Inspect assets)

These files were identified by path and surrounding project documentation; their contents were not deserialized or executed. SHA-256 and byte size were calculated from the files.

| State | File | Size | SHA-256 | Provenance / incompatibility |
| --- | --- | ---: | --- | --- |
| INCOMPATIBLE | `D:\DLCV pro\artifacts\checkpoints\siamese_resnet50.pt` | 96,462,040 | `A7BCD17DFBF6C76C5E43F91E9EE0BF9FCBDD175F7A256059AAFDD1AAC06768FB` | BagVision ABO handbag product-identity metric learning; retrieval embedding, not panel boxes. |
| INCOMPATIBLE | `D:\DLCV pro\artifacts\checkpoints\siamese_resnet50_last.pt` | 220,412,311 | `DED797E09891EED68EFB12ADB4966276F305FFEE7E3015E0BFC0F22BE05A847E` | Same unrelated handbag project; checkpoint format is not the Solar Inspect role contract. |
| INCOMPATIBLE | `D:\DLCV pro\artifacts\checkpoints\triplet_resnet50.pt` | 96,461,528 | `93BF51E389CD775713BE4170DB1422094BBA961E3F5C1821EACC05B3C330D33F` | BagVision handbag identity triplet-learning model. |
| INCOMPATIBLE | `D:\DLCV pro\artifacts\checkpoints\triplet_resnet50_last.pt` | 220,411,735 | `9A28C3F4F1A4983F9350144EDC0826777BC185A2768E36B4A6AF982213847608` | BagVision handbag identity triplet-learning model. |
| INCOMPATIBLE | `D:\DLCV pro\artifacts\checkpoints\triplet_resnet50_random.pt` | 96,463,909 | `3A28B9A03B0278BCD30C29E56E48AC74F50D381A5F9850681681C344A2EF6BED` | BagVision handbag identity triplet-learning model. |
| INCOMPATIBLE | `D:\DLCV pro\artifacts\checkpoints\triplet_resnet50_random_last.pt` | 220,414,830 | `CB346E3310F258C7C55B78264F68EB4FF0AD8CE853909BC1C136B5CC713B16DD` | BagVision handbag identity triplet-learning model. |
| INCOMPATIBLE | `D:\CyplaneX\ml\models\cyaplanex_model.onnx` | 2,080 | `74C7FD44D5F74CC4F7EA247465C2BD218E5678E15AED018D8D7FDDC85976056A` | CyplaneX aircraft bearing/sensor fault classifier; six telemetry features, not images. |
| INCOMPATIBLE | `D:\CyplaneX\ml\models\cyaplanex_model.onnx.data` | 3,136 | `78BE3814B0A7C416169E8F6617C540987F3640D14C0482C00EB746A5DBE1E709` | External data file for the unrelated CyplaneX model. |
| INCOMPATIBLE | `D:\CyplaneX\ml\models\cyaplanex_production_model.joblib` | 257,479 | `95AE7EF37E1FD3F32DE96F33F60C2971514CA8EA21FC22A72D632F3166AF643B` | Gradient-boosted telemetry classifier for aircraft bearing conditions. |
| INCOMPATIBLE | `D:\Git\usr\share\vim\vim91\tutor\tutor1.pt` | 37,094 | `5655757D90F3A6E54E5E4166AAA2FE3EE037C46154312FF8C1F05A3BC38C7DDE` | Vim tutorial language data, not a machine-learning checkpoint. |

The other two local projects' README/configuration identify their intended tasks and class/feature contracts. No Solar Inspect model is inferred from a filename. No unrelated checkpoint was loaded.

## Runtime readiness

- Solar Inspect model paths are configured in `backend/vision/config.py`.
- Current health/readiness reports all three roles `MODEL_UNAVAILABLE` because their `.pt` files are absent.
- The backend venv has OpenCV, Pillow and NumPy, but `torch` and `ultralytics` are not installed. `backend/requirements.txt` declares both; current environment is not ready to train or load YOLO checkpoints.
- No compatible CUDA/PyTorch device was verified in this environment.

## Re-run the project-local asset check

From the repository root:

```powershell
rg --files --hidden -g '*.pt' -g '*.pth' -g '*.onnx' -g '*.engine' -g 'data.yaml' -g 'dataset.yaml' -g 'manifest.json' -g '!**/node_modules/**' -g '!**/.venv/**' -g '!**/.git/**'
Get-ChildItem backend/models -File | Get-FileHash -Algorithm SHA256
```

Before onboarding a supplied model, follow [model_asset_onboarding.md](model_asset_onboarding.md), verify the checkpoint checksum and class names against the loaded model, and run real-image smoke tests plus an independent held-out evaluation.
