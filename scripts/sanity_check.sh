#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -f "$ROOT_DIR/.conda/envs/pinn311/bin/python" ]]; then
  export PATH="$ROOT_DIR/.conda/envs/pinn311/bin:$PATH"
fi

python --version
pip --version
python -c "import torch; print(torch.__version__)"
python -c "import numpy, scipy, matplotlib, pandas, yaml, sklearn, tqdm; print('IMPORT_OK')"
python -c "import torch; print(torch.cuda.is_available())"

RUN_NAME="poisson_uniform_sanity"
python -m src.train --config configs/poisson.yaml --run_name "$RUN_NAME" --epochs 30 --seed 7
python -m src.eval --config configs/poisson.yaml --run_dir "experiments/runs/${RUN_NAME}"
python -m src.plot --config configs/poisson.yaml --run_dir "experiments/runs/${RUN_NAME}"
python -m src.aggregate_results --error_threshold 2e-2

for req in metrics.json config_snapshot.yaml train_log.csv; do
  test -f "experiments/runs/${RUN_NAME}/${req}"
done
ls "experiments/runs/${RUN_NAME}/figures"/*.png >/dev/null

echo "[sanity_check] OK"
