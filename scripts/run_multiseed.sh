#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

CONFIG_PATH="${1:-configs/ablation_uniform.yaml}"
SEEDS_STR="${2:-42 43 44}"
RUN_PREFIX="${3:-}"

if [[ ! -f "$CONFIG_PATH" ]]; then
  echo "[run_multiseed] config not found: $CONFIG_PATH" >&2
  exit 1
fi

if [[ -f "$ROOT_DIR/.conda/envs/pinn311/bin/python" ]]; then
  export PATH="$ROOT_DIR/.conda/envs/pinn311/bin:$PATH"
fi

if [[ -z "$RUN_PREFIX" ]]; then
  RUN_PREFIX="$(python - <<'PY' "$CONFIG_PATH"
import sys, yaml
cfg = yaml.safe_load(open(sys.argv[1], 'r', encoding='utf-8')) or {}
print(cfg.get('run', {}).get('run_name', 'multiseed'))
PY
)"
fi

echo "[run_multiseed] config=$CONFIG_PATH"
echo "[run_multiseed] run_prefix=$RUN_PREFIX"
echo "[run_multiseed] seeds=$SEEDS_STR"

failed=0
for seed in $SEEDS_STR; do
  run_name="${RUN_PREFIX}_seed${seed}"
  echo "[run_multiseed] -> running $run_name"
  if ! bash scripts/run_single.sh "$CONFIG_PATH" "$run_name" "$seed"; then
    failed=$((failed + 1))
    echo "[run_multiseed] failed: $run_name" >&2
  fi
done

python -m src.aggregate_results

if [[ "$failed" -gt 0 ]]; then
  echo "[run_multiseed] completed with failures=$failed" >&2
  exit 1
fi

echo "[run_multiseed] all runs succeeded"
