#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

CONFIG_PATH="${1:-configs/poisson.yaml}"
RUN_NAME="${2:-}"
SEED_ARG="${3:-}"

if [[ ! -f "$CONFIG_PATH" ]]; then
  echo "[run_single] config not found: $CONFIG_PATH" >&2
  exit 1
fi

if [[ -f "$ROOT_DIR/.conda/envs/pinn311/bin/python" ]]; then
  export PATH="$ROOT_DIR/.conda/envs/pinn311/bin:$PATH"
fi

if [[ -z "$RUN_NAME" ]]; then
  RUN_NAME="$(python - <<'PY' "$CONFIG_PATH"
import sys, yaml
cfg = yaml.safe_load(open(sys.argv[1], 'r', encoding='utf-8')) or {}
print(cfg.get('run', {}).get('run_name', 'unnamed_run'))
PY
)"
fi

RUN_DIR="experiments/runs/${RUN_NAME}"
LOG_DIR="experiments/logs"
mkdir -p "$RUN_DIR" "$LOG_DIR"

STAMP="$(date +%Y%m%d_%H%M%S)"
LOG_FILE="$LOG_DIR/${RUN_NAME}_${STAMP}.log"

TRAIN_CMD=(python -m src.train --config "$CONFIG_PATH" --run_name "$RUN_NAME")
if [[ -n "$SEED_ARG" ]]; then
  TRAIN_CMD+=(--seed "$SEED_ARG")
fi

{
  echo "[run_single] root: $ROOT_DIR"
  echo "[run_single] config: $CONFIG_PATH"
  echo "[run_single] run_name: $RUN_NAME"
  echo "[run_single] run_dir: $RUN_DIR"
  if [[ -n "$SEED_ARG" ]]; then
    echo "[run_single] seed override: $SEED_ARG"
  fi

  "${TRAIN_CMD[@]}"
  python -m src.eval --config "$CONFIG_PATH" --run_dir "$RUN_DIR"
  python -m src.plot --config "$CONFIG_PATH" --run_dir "$RUN_DIR"

  for req in metrics.json config_snapshot.yaml train_log.csv; do
    if [[ ! -f "$RUN_DIR/$req" ]]; then
      echo "[run_single] missing required artifact: $RUN_DIR/$req" >&2
      exit 1
    fi
  done
  if ! ls "$RUN_DIR/figures"/*.png >/dev/null 2>&1; then
    echo "[run_single] missing figure PNG artifacts in: $RUN_DIR/figures" >&2
    exit 1
  fi
  echo "[run_single] success: $RUN_DIR"
} 2>&1 | tee "$LOG_FILE"

