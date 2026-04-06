#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

SEED="${1:-42}"
EPOCHS_OVERRIDE="${2:-}"

if [[ -f "$ROOT_DIR/.conda/envs/pinn311/bin/python" ]]; then
  export PATH="$ROOT_DIR/.conda/envs/pinn311/bin:$PATH"
fi

configs=(
  "configs/ablation_uniform.yaml"
  "configs/ablation_residual.yaml"
  "configs/ablation_hybrid.yaml"
)

for cfg in "${configs[@]}"; do
  if [[ ! -f "$cfg" ]]; then
    echo "[run_batch] missing config: $cfg" >&2
    exit 1
  fi

done

for cfg in "${configs[@]}"; do
  base_run="$(python - <<'PY' "$cfg"
import sys, yaml
cfg = yaml.safe_load(open(sys.argv[1], 'r', encoding='utf-8')) or {}
print(cfg.get('run', {}).get('run_name', 'unknown_run'))
PY
)"
  run_name="${base_run}_seed${SEED}"

  if [[ -n "$EPOCHS_OVERRIDE" ]]; then
    python -m src.train --config "$cfg" --run_name "$run_name" --seed "$SEED" --epochs "$EPOCHS_OVERRIDE"
    python -m src.eval --config "$cfg" --run_dir "experiments/runs/${run_name}"
    python -m src.plot --config "$cfg" --run_dir "experiments/runs/${run_name}"
  else
    bash scripts/run_single.sh "$cfg" "$run_name" "$SEED"
  fi

done

python -m src.aggregate_results

echo "[run_batch] completed seed=${SEED}"
