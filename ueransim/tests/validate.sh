#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
PYTHON="$PWD/.venv/bin/python"
[[ -x "$PYTHON" ]] || { echo 'Create .venv and install vehicles/requirements.txt'; exit 1; }
find ueransim vehicles -type f -name '*.sh' -print0 | xargs -0 -r -n1 bash -n
CACHE_DIR="$(mktemp -d)"
trap 'rm -rf -- "$CACHE_DIR"' EXIT
"$PYTHON" -X "pycache_prefix=$CACHE_DIR" -m compileall -q ueransim/scripts ueransim/tests vehicles
"$PYTHON" -m pytest -q vehicles/tests
"$PYTHON" ueransim/tests/test_routing_recovery.py
bash ueransim/tests/test_process_shutdown.sh
sudo ./ueransim/tests/test_lab_protection.sh
sudo ./ueransim/tests/test_routing.sh
sudo ./ueransim/tests/test_vehicle_lifecycle.sh
