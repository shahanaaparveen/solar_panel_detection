# Isolated PVIS-10K crop environment

This image is for CPU preprocessing only. It does not modify the FastAPI environment or include training dependencies. Ubuntu 22.04 supplies its matching Python/GDAL bindings; crop/COCO dependencies, including the upstream crop script's pandas import, are pinned in the Dockerfile. The PVDataset code is mounted read-only at runtime.

Build on a Linux host or Docker Desktop with network access:

```bash
docker build -t solar-inspect-pvis-preprocess:phase8 \
  -f backend/training/preprocess_linux/Dockerfile backend/training/preprocess_linux
```

Before the full run, set `PVIS_DATA_ROOT` to the verified/extracted 12-station training tree, `PVDATASET_ROOT` to the inspected official checkout at revision `dcc12f74240eedfca02ce928e36467e36540873a`, and `CROP_ROOT` to a new writable path outside Git. Ensure adequate free storage for hundreds of thousands of 512 px JPEGs. The command below runs the official image and annotation crop scripts station by station; existing output station folders cause the official crop script to fail rather than overwrite.

```bash
docker run --rm \
  -v "$PVIS_DATA_ROOT:/data/pvis10k:ro" \
  -v "$PVDATASET_ROOT:/opt/PVDataset:ro" \
  -v "$CROP_ROOT:/outputs" \
  solar-inspect-pvis-preprocess:phase8 \
  -lc 'set -euo pipefail
    cd /opt/PVDataset
    python -c "from osgeo import gdal; import shapely, pycocotools; print(gdal.VersionInfo(\"--version\"), shapely.__version__)"
    for station in 009 010 012 016 017 018 019 020 021 029 033 034; do
      python preprocess/crop.py --input-dir "/data/pvis10k/train/$station" --output-dir "/outputs/train-crop/$station" --extension .jpg
      python preprocess/crop_coco.py --input-json "/data/pvis10k/train/$station/instances.json" --patch-image-dir "/outputs/train-crop/$station/images" --output-json "/outputs/train-crop/$station/instances.json"
    done'
```

The current Windows training venv does not include `osgeo`, and the container has not yet been built. No crops or overlays are claimed. Before a full run, verify free space, run a one-image pilot into a distinct fresh directory, compare tile windows/annotations to source coordinates, and inspect actual ground-truth overlays. Record all skipped tiny/invalid objects and zero-window exclusions from official reports; do not silently alter the official 5 px filter or 60% zero-window rule.
