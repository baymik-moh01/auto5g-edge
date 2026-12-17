#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../scripts/process_helpers.sh"
# Use exec so the test owns exactly one child process.
sleep 60 &
pid=$!
trap 'kill -KILL "$pid" 2>/dev/null || true' EXIT
stop_process "$pid"
! kill -0 "$pid" 2>/dev/null
# Synchronize readiness before TERM; ignored signal survives exec.
tmp=$(mktemp)
trap 'kill -KILL "$pid" 2>/dev/null || true; rm -f "$tmp"' EXIT
bash -c 'trap "" TERM; echo ready > "$1"; exec sleep 60' _ "$tmp" &
pid=$!
for ((i=0;i<50;i++)); do [[ -s "$tmp" ]] && break; sleep .1; done
[[ -s "$tmp" ]]
start=$SECONDS
stop_process "$pid"
! kill -0 "$pid" 2>/dev/null
(( SECONDS - start <= 9 ))
echo 'PASS: TERM and bounded KILL escalation'
