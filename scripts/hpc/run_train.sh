#!/usr/bin/env bash
set -euo pipefail

: "${PROJECT_DIR:?Set PROJECT_DIR}"
: "${CONDA_ENV_NAME:=iota5201-rl}"
: "${EXPERIMENT_CONFIG:?Set EXPERIMENT_CONFIG}"

cd "$PROJECT_DIR"
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
conda run -n "$CONDA_ENV_NAME" python scripts/train.py --config "$EXPERIMENT_CONFIG" "$@"
