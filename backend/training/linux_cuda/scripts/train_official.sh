#!/usr/bin/env bash
set -euo pipefail
python /opt/solar-inspect-scripts/verify_gpu.py --minimum-gpus 2 --require-dataset
test -d /opt/PVDataset/mmdetection/configs/pv-detect || {
  echo "PVDataset config overlay was not found in the mounted checkout." >&2; exit 2;
}
test -d "$PVIS_DATA_ROOT/train-crop" || { echo "Prepared official train-crop split missing: $PVIS_DATA_ROOT/train-crop" >&2; exit 2; }
test -n "${TRAIN_OUTPUT_DIR:-}" || { echo "Set TRAIN_OUTPUT_DIR under /outputs." >&2; exit 2; }
case "$TRAIN_OUTPUT_DIR" in
  /outputs/*) ;;
  *) echo "TRAIN_OUTPUT_DIR must be a fresh path under /outputs." >&2; exit 2 ;;
esac
INITIALIZATION_CHECKPOINT="$CHECKPOINT_ROOT/resnet50-0676ba61.pth"
test -f "$INITIALIZATION_CHECKPOINT" || {
  echo "Verified ResNet-50 initialization missing: $INITIALIZATION_CHECKPOINT" >&2; exit 2;
}
CONFIG="/opt/PVDataset/mmdetection/configs/pv-detect/mask-rcnn_r50_fpn_1x_pv_panel.py"
test -f "$CONFIG" || { echo "Official Mask R-CNN config not found: $CONFIG" >&2; exit 2; }
DERIVED_CONFIG="$TRAIN_OUTPUT_DIR/phase11_1_mask_rcnn_derived.py"
CONFIG_MANIFEST="$TRAIN_OUTPUT_DIR/phase11_1_mask_rcnn_config_manifest.json"
python /opt/solar-inspect-scripts/prepare_official_config.py \
  --source-config "$CONFIG" \
  --data-root "$PVIS_DATA_ROOT" \
  --initialization-checkpoint "$INITIALIZATION_CHECKPOINT" \
  --output-config "$DERIVED_CONFIG" \
  --manifest "$CONFIG_MANIFEST"
bash tools/dist_train.sh "$DERIVED_CONFIG" 2 --work-dir "$TRAIN_OUTPUT_DIR"
