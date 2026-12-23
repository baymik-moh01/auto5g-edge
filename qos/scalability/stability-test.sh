#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

mkdir -p results-retest

for N in 20; do

    echo "========== TEST $N UE =========="

    sudo bash start-ues.sh "$N"

    sleep 10

    sudo bash configure-routes.sh "$N"

    D="results-retest/${N}UE"
    mkdir -p "$D"

    date -u > "$D/start.txt"

    free -m > "$D/memory-before.txt"

    pgrep -c -x nr-ue > "$D/ue-count.txt"

    ip -br -4 addr | grep car > "$D/interfaces.txt"

    test "$(cat "$D/ue-count.txt")" -eq "$N"
    test "$(wc -l < "$D/interfaces.txt")" -eq "$((2*N))"

    ps -C nr-ue -o pid,%cpu,%mem,rss \
        > "$D/ue-resources.txt"

    vmstat -t 1 60 > "$D/ran-resources.txt" &
    MON=$!

    PIDS=()

    echo "Starting $N simultaneous UDP flows"

    for I in $(seq 1 "$N"); do

        timeout 75s iperf3 \
            -c 192.168.56.10 \
            -p "$((5300 + I))" \
            -B "10.61.0.$I" \
            -u -b 1M -t 60 -J \
            > "$D/udp-$I.json" \
            2> "$D/udp-$I.err" &

        PIDS+=("$!")
    done

    sleep 3

    echo "Measuring Safety latency"

    for I in $(seq 1 "$N"); do

        ping -D \
            -I "10.60.0.$I" \
            -i 0.2 -w 50 \
            192.168.56.10 \
            > "$D/ping-$I.txt" 2>&1 &

        PIDS+=("$!")
    done

    for PID in "${PIDS[@]}"; do
        wait "$PID" || true
    done

    wait "$MON" || true

    free -m > "$D/memory-after.txt"

    date -u > "$D/end.txt"

    echo "COMPLETE: $N UE"

done

echo "=== ALL BENCHMARKS FINISHED ==="
