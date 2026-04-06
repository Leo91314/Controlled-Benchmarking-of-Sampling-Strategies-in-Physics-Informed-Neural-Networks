#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT_DIR"

CONFIG_PATH="${1:-configs/ablation_uniform.yaml}"
SEEDS="${2:-42}"

for seed in $SEEDS; do
  base_run="$(python - <<'PY' "$CONFIG_PATH"
import sys, yaml
cfg = yaml.safe_load(open(sys.argv[1], 'r', encoding='utf-8')) or {}
print(cfg.get('run', {}).get('run_name', 'sakana_run'))
PY
)"
  bash scripts/run_single.sh "$CONFIG_PATH" "${base_run}_seed${seed}" "$seed"
done

python -m src.aggregate_results

echo "[sakana-template] completed in controlled mode"
