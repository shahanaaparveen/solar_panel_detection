FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-venv python3-pip python3-gdal gdal-bin \
      python3-numpy python3-pil ca-certificates && \
    rm -rf /var/lib/apt/lists/*

RUN python3 -m venv --system-site-packages /opt/pvis-preprocess && \
    /opt/pvis-preprocess/bin/python -m pip install --no-cache-dir \
      numpy==1.26.4 Pillow==10.4.0 shapely==2.0.7 \
      pycocotools==2.0.10 tqdm==4.67.1 pandas==2.2.3 && \
    /opt/pvis-preprocess/bin/python -c "from osgeo import gdal; import numpy, PIL, shapely, pycocotools, pandas; print('GDAL', gdal.VersionInfo('--version')); print('NumPy', numpy.__version__, 'Pillow', PIL.__version__, 'Shapely', shapely.__version__, 'pandas', pandas.__version__)"

ENV PATH="/opt/pvis-preprocess/bin:${PATH}"
WORKDIR /opt/PVDataset
ENTRYPOINT ["/bin/bash"]
