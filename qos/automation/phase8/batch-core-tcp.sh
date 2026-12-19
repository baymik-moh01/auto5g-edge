#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/auto5g-phase8"

EDGE="http://10.43.250.218:8000"

wait_file() {
    local file="$1"
    local deadline=$((SECONDS + ${2:-300}))

    until [[ -f "$file" ]]; do
        if (( SECONDS >= deadline )); then
            echo "TIMEOUT: $file" >&2
            return 1
        fi
        sleep 1
    done
}

snapshot() {
    sudo -n kubectl exec -n free5gc \
        deployment/free5gc-free5gc-upf-upf -- sh -c '
        tc -s class show dev eth0
        tc -s qdisc show dev eth0
        iptables -t mangle -L POSTROUTING -n -v
    '
}

for SPEC in "$@"; do

    SCENARIO="${SPEC%:*}"
    REP="${SPEC#*:}"

    case "$SCENARIO" in
        SL0|SL2-NL|SL3-NL) LOAD=0 ;;
        SL1|SL2|SL3) LOAD=15 ;;
        *) echo "Invalid scenario"; exit 1 ;;
    esac

    RUN="${SCENARIO}-2UE-${LOAD}M-R${REP}"
    D="qos/tcp-results/$RUN"

    echo "=== WAITING FOR $RUN ==="

    wait_file "$D/.prepare" 300

    sudo -v

    echo "=== RESETTING EDGE ==="

    sudo -n kubectl get pods -n auto5g-edge -o name |
        grep '^pod/auto5g-edge-' |
        xargs -r sudo -n kubectl delete -n auto5g-edge

    sudo -n kubectl rollout status \
        deployment/auto5g-edge \
        -n auto5g-edge --timeout=120s

    echo "=== WAITING FOR EDGE SERVICE ==="

    READY=0

    for attempt in $(seq 1 30); do
        if curl -fsS --max-time 3 "$EDGE/health" 2>/dev/null; then
            READY=1
            echo
            break
        fi
        sleep 2
    done

    if (( READY == 0 )); then
        echo "ERROR: Edge health timeout"
        exit 1
    fi

    curl -fsS "$EDGE/events" | python3 -c \
        'import json,sys; assert not json.load(sys.stdin)["events"]'

    curl -fsS "$EDGE/vehicles" | python3 -c \
        'import json,sys; assert not json.load(sys.stdin)["vehicles"]'

    snapshot > "$D/qos-before.txt"

    touch "$D/.edge-ready"

    echo "=== WAITING FOR RUN METADATA ==="

    wait_file "$D/run.json" 240

    cat "$D/run.json"
    echo

    timeout 240s python3 qos/scripts/resources.py \
        --run-dir "$D" \
        --source-vm vm1 \
        > "$D/resources-vm1-launcher.log" 2>&1 &
    P1=$!

    timeout 240s python3 qos/scripts/commands.py \
        --run-dir "$D" \
        --edge-url "$EDGE" \
        --source-vm vm1 \
        > "$D/commands-launcher.log" 2>&1 &
    P2=$!

    touch "$D/.core-started"

    FAIL=0

    wait "$P1" || FAIL=1
    wait "$P2" || FAIL=1

    snapshot > "$D/qos-after.txt"

    curl -fsS "$EDGE/events" \
        > "$D/events-final.json"

    curl -fsS "$EDGE/vehicles" \
        > "$D/vehicles-final.json"

    sudo -n journalctl -k -b --no-pager |
        grep -Ei 'soft lockup|hard lockup|rcu.*stall|clocksource.*long readout' \
        > "$D/kernel-vm1.txt" || true

    if (( FAIL )); then
        echo "FAILED: $RUN"
        touch "$D/.core-failed"
        exit 1
    fi

    touch "$D/.core-done"

    echo "=== CORE COLLECTION COMPLETE: $RUN ==="

done

echo "=== CORE BATCH FINISHED ==="
