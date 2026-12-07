ARG CUDA_TOOLKIT_BASE=nvidia/cuda:12.6.3-devel-ubuntu22.04
FROM ${CUDA_TOOLKIT_BASE} AS cuda-toolkit

# Python patch and model packages follow the upstream PVIS-10K experiment record.
FROM python:3.9.23-slim-bookworm
COPY --from=cuda-toolkit /usr/local/cuda-12.6 /usr/local/cuda-12.6
ENV CUDA_HOME=/usr/local/cuda-12.6 \
    PATH=/usr/local/cuda-12.6/bin:${PATH} \
    LD_LIBRARY_PATH=/usr/local/cuda-12.6/lib64:${LD_LIBRARY_PATH} \
    MMCV_WITH_OPS=1 \
    FORCE_CUDA=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential git libglib2.0-0 libgl1 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /opt
COPY requirements-upstream-core.lock /opt/requirements-upstream-core.lock
RUN python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cu128 \
      --extra-index-url https://pypi.org/simple \
      -r /opt/requirements-upstream-core.lock

# Build full MMCV with compiled CUDA operators, not mmcv-lite.
ARG MMCV_REF=v2.1.0
ARG MMDET_REF=v3.2.0
RUN git clone --depth 1 --branch ${MMCV_REF} https://github.com/open-mmlab/mmcv.git /opt/mmcv && \
    cd /opt/mmcv && python -m pip install --no-cache-dir --no-build-isolation -v -e . && \
    git clone --depth 1 --branch ${MMDET_REF} https://github.com/open-mmlab/mmdetection.git /opt/mmdetection && \
    cd /opt/mmdetection && python -m pip install --no-cache-dir --no-build-isolation -e .

COPY scripts /opt/solar-inspect-scripts
WORKDIR /opt/mmdetection
ENTRYPOINT ["bash", "/opt/solar-inspect-scripts/entrypoint.sh"]
