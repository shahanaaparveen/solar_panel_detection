#!/usr/bin/env bash
set -euo pipefail

command_name="${1:-gpu-check}"
if [[ -n "${PVIS_DATA_ROOT:-}" && -d "$PVIS_DATA_ROOT" ]]; then
  ln -sfn "$PVIS_DATA_ROOT" /opt/mmdetection/data
fi
case "$command_name" in
  gpu-check)
    shift || true
    exec python /opt/solar-inspect-scripts/verify_gpu.py "$@"
    ;;
  train-mask-rcnn)
    shift || true
    exec bash /opt/solar-inspect-scripts/train_official.sh "$@"
    ;;
  eval-final-nine)
    shift || true
    exec bash /opt/solar-inspect-scripts/evaluate_final_nine.sh "$@"
    ;;
  *)
    echo "Unknown command: $command_name (gpu-check, train-mask-rcnn, eval-final-nine)" >&2
    exit 2
    ;;
esac
