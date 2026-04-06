#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ROOT_DIR}/environment/environment.yml"
REQ_FILE="${ROOT_DIR}/environment/requirements.txt"
ENV_PREFIX="${ENV_PREFIX:-${ROOT_DIR}/.conda/envs/pinn311}"
FALLBACK_VENV="${ROOT_DIR}/.venv-py311"

log() { printf '[setup_remote] %s\n' "$*"; }

run_import_checks() {
  local py_exec="$1"
  log "Using python: $py_exec"
  "$py_exec" --version
  "$py_exec" -m pip --version
  "$py_exec" -c "import torch; print(torch.__version__)"
  "$py_exec" -c "import numpy, scipy, matplotlib, pandas, yaml, sklearn, tqdm; print('IMPORT_OK')"
  "$py_exec" -c "import torch; print(torch.cuda.is_available())"
}

setup_with_conda() {
  local conda_base
  conda_base="$(conda info --base)"
  # shellcheck disable=SC1091
  source "${conda_base}/etc/profile.d/conda.sh"

  if [ -d "$ENV_PREFIX" ]; then
    log "Conda env exists, updating: $ENV_PREFIX"
    conda env update --prefix "$ENV_PREFIX" --file "$ENV_FILE" --prune
  else
    log "Creating conda env: $ENV_PREFIX"
    conda env create --prefix "$ENV_PREFIX" --file "$ENV_FILE"
  fi

  local py_exec="$ENV_PREFIX/bin/python"
  if [ ! -x "$py_exec" ]; then
    log "ERROR: expected python not found in conda env: $py_exec"
    return 1
  fi

  run_import_checks "$py_exec"
  log "Conda setup completed. Activate via: conda activate $ENV_PREFIX"
}

setup_with_venv_fallback() {
  log "Conda unavailable; using venv fallback at: $FALLBACK_VENV"

  if command -v python3.11 >/dev/null 2>&1; then
    PY311_BIN="$(command -v python3.11)"
  elif command -v python3 >/dev/null 2>&1; then
    PY311_BIN="$(command -v python3)"
  else
    log "ERROR: python3.11/python3 not found for fallback"
    return 1
  fi

  if [ ! -d "$FALLBACK_VENV" ]; then
    "$PY311_BIN" -m venv "$FALLBACK_VENV"
  fi

  local py_exec="$FALLBACK_VENV/bin/python"
  "$py_exec" -m pip install --upgrade pip
  "$py_exec" -m pip install -r "$REQ_FILE"

  run_import_checks "$py_exec"
  log "Venv fallback setup completed. Activate via: source $FALLBACK_VENV/bin/activate"
}

main() {
  cd "$ROOT_DIR"
  log "Project root: $ROOT_DIR"

  if command -v conda >/dev/null 2>&1; then
    log "Conda detected, using conda as primary path"
    setup_with_conda
  else
    setup_with_venv_fallback
  fi
}

main "$@"
