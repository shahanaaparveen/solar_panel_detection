#!/usr/bin/env bash
set -euo pipefail
python /opt/solar-inspect-scripts/verify_gpu.py --minimum-gpus 1
test -n "${CHECKPOINT_PATH:-}" && test -f "$CHECKPOINT_PATH" || {
  echo "Set CHECKPOINT_PATH to a real checkpoint mounted under /checkpoints." >&2; exit 2;
}
test -n "${FINAL_NINE_EVAL_SCRIPT:-}" && test -f "$FINAL_NINE_EVAL_SCRIPT" || {
  echo "Set FINAL_NINE_EVAL_SCRIPT to a reviewed copy excluding diagnostic station 024." >&2; exit 2;
}
if grep -q "024" "$FINAL_NINE_EVAL_SCRIPT"; then
  echo "Refusing final scoring: evaluator copy still mentions station 024." >&2; exit 2
fi
test -n "${EVAL_OUTPUT_DIR:-}" || { echo "Set EVAL_OUTPUT_DIR under /outputs." >&2; exit 2; }
test -n "${CONFIG_PATH:-}" && test -f "$CONFIG_PATH" || {
  echo "Set CONFIG_PATH to the frozen official model configuration." >&2; exit 2;
}
python "$FINAL_NINE_EVAL_SCRIPT" --config "$CONFIG_PATH" --checkpoint "$CHECKPOINT_PATH" \
  --test-root "$PVIS_DATA_ROOT/test" --out-dir "$EVAL_OUTPUT_DIR"
