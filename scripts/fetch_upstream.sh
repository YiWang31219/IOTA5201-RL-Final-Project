#!/usr/bin/env bash
set -euo pipefail

repository_url="https://github.com/xiaotianliu01/Multi-Agent-Deep-Reinforcement-Learning-on-Multi-Echelon-Inventory-Management.git"
commit="a7e5a3e83e21565a5799483bc534e39635ec65dd"
project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
destination="${1:-upstream/original_repository}"
target="${project_root}/${destination}"

case "${target}" in
  "${project_root}"/*) ;;
  *) echo "Destination must remain inside the project: ${target}" >&2; exit 1 ;;
esac

if [[ -d "${target}/.git" ]]; then
  actual="$(git -c "safe.directory=${target}" -C "${target}" rev-parse HEAD)"
  [[ "${actual}" == "${commit}" ]] || {
    echo "Existing upstream checkout is at ${actual}; expected ${commit}. It was not modified." >&2
    exit 1
  }
  [[ -z "$(git -c "safe.directory=${target}" -C "${target}" status --porcelain)" ]] || {
    echo "Existing upstream checkout has local changes. It was not modified." >&2
    exit 1
  }
  echo "Pinned upstream checkout already present: ${target}"
  exit 0
fi

if [[ -e "${target}" ]] && [[ -n "$(find "${target}" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
  echo "Destination exists and is not an upstream Git checkout: ${target}" >&2
  exit 1
fi

mkdir -p "$(dirname "${target}")"
git clone "${repository_url}" "${target}"
git -c "safe.directory=${target}" -C "${target}" checkout --detach "${commit}"
actual="$(git -c "safe.directory=${target}" -C "${target}" rev-parse HEAD)"
[[ "${actual}" == "${commit}" ]] || { echo "Pinned checkout verification failed" >&2; exit 1; }
echo "Fetched official upstream commit ${commit} to ${target}"

