#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

BIN="/home/projet/auto5g-lab/UERANSIM/build/nr-ue"
COUNT="${1:-5}"

[[ "$COUNT" =~ ^(5|10|20)$ ]] || exit 1

mkdir -p logs pids

for I in $(seq -w 01 "$COUNT"); do

    if [[ -f "pids/ue-$I.pid" ]]; then
        PID=$(cat "pids/ue-$I.pid")

        if kill -0 "$PID" 2>/dev/null; then
            echo "UE-$I already running"
            continue
        fi
    fi

    nohup "$BIN" \
        -c "$PWD/private/ue-$I.yaml" \
        -r -l \
        > "logs/ue-$I.log" 2>&1 < /dev/null &

    echo "$!" > "pids/ue-$I.pid"

    echo "UE-$I started"

    sleep 2
done
