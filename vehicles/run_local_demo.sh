#!/usr/bin/env bash
# Demo locale SANS 5G : mock API + 2 agents. A lancer depuis la racine du depot.
#   ./vehicles/run_local_demo.sh            (Ctrl+C pour arreter)
set -euo pipefail
PORT="${PORT:-8000}"
export EDGE_URL="http://127.0.0.1:${PORT}"
pids=()
cleanup() { kill "${pids[@]}" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

python3 -m uvicorn mock_api:app --app-dir vehicles/mocks --port "$PORT" --log-level warning & pids+=($!)
sleep 1.5
python3 vehicles/src/agent.py --vehicle CAR-01 & pids+=($!)
python3 vehicles/src/agent.py --vehicle CAR-02 & pids+=($!)
wait
