#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="iota5201-rl"
PYTHON_VERSION="3.9.7"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Prevent a user's site-packages from leaking into the project environment.
export PYTHONNOUSERSITE=1

if ! command -v conda >/dev/null 2>&1; then
  echo "conda was not found on PATH" >&2
  exit 1
fi

if conda env list | awk '{print $1}' | grep -Fxq "${ENV_NAME}"; then
  echo "Reusing existing Conda environment: ${ENV_NAME}"
else
  conda create -n "${ENV_NAME}" "python=${PYTHON_VERSION}" "pip=21.2.4" -y
fi

conda run -n "${ENV_NAME}" python -m pip install --isolated --no-cache-dir \
  -r "${ROOT_DIR}/requirements.txt"

conda run -n "${ENV_NAME}" python "${ROOT_DIR}/scripts/check_environment.py" \
  --output "${ROOT_DIR}/work/environment_checks/environment_check.json"
