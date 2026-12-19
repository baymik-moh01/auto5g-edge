#!/usr/bin/env bash
set -euo pipefail

cd "$HOME/auto5g-phase8"

PHASE7="$HOME/auto5g-phase7"
UERANSIM="$HOME/auto5g-lab/UERANSIM"
PYTHON="$HOME/auto5g-phase6/.venv/bin/python"

EDGE="http://10.43.250.218:8000"
CORE="192.168.56.10"
REMOTE="projet@$CORE"
SOCK="$HOME/.ssh/auto5g-phase8.sock"

REV="9d4af4959de3627c405c089070eb43267b5d50c3"

remote() {
    ssh -S "$SOCK" -o BatchMode=yes "$REMOTE" "$@"
}

wait_remote() {
    local file="$1"
    local deadline=$((SECONDS + ${2:-180}))

    until remote "test -f ~/auto5g-phase8/$file"; do
        if (( SECONDS >= deadline )); then
            echo "TIMEOUT: $file" >&2
            return 1
        fi
        sleep 1
    done
}

run_one() (
    set -euo pipefail

    SPEC="$1"
    SCENARIO="${SPEC%:*}"
    REP="${SPEC#*:}"

    case "$SCENARIO" in
        SL0|SL1)
            MODE=baseline
            PROBE_SLICE=baseline
            LOAD_SLICE=baseline
            ;;
        SL2|SL2-NL|SL3|SL3-NL)
            MODE=two-slices
            PROBE_SLICE=safety
            LOAD_SLICE=telemetry
            ;;
        *) exit 1 ;;
    esac

    case "$SCENARIO" in
        SL0|SL2-NL|SL3-NL) LOAD=0 ;;
        SL1|SL2|SL3) LOAD=15 ;;
    esac

    RUN="${SCENARIO}-2UE-${LOAD}M-R${REP}"
    D="qos/results/$RUN"

    test ! -e "$D"

    TMP="$(mktemp -d)"
    GATE="$TMP/start"
    V1=""
    V2=""

    cleanup() {
        set +e
        echo "=== CLEANING UP VEHICLES ==="

        for F in "$TMP"/CAR-*.pid; do
            [[ -f "$F" ]] || continue
            sudo -n kill -TERM "$(cat "$F")" 2>/dev/null
        done

        [[ -z "$V1" ]] || wait "$V1"
        [[ -z "$V2" ]] || wait "$V2"

        rm -f "$GATE"

        echo "Vehicle cleanup finished"

        ip -br -4 addr | grep car || true
    }

    trap cleanup EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM

    sudo -v

    echo "=== PREPARING $RUN ==="

    remote "cd ~/auto5g-phase8 && mkdir '$D' && touch '$D/.prepare'"

    wait_remote "$D/.edge-ready" 180

    start_vehicle() {
        local CAR="$1"

        sudo -n env \
            UERANSIM_DIR="$UERANSIM" \
            PYTHON_BIN="$PYTHON" \
            EDGE_URL="$EDGE" \
            START_GATE="$GATE" \
            GATE_TIMEOUT=900 \
            bash -c '
                echo $$ > "$1"
                shift
                exec bash "$@"
            ' _ "$TMP/$CAR.pid" \
            "$PHASE7/ueransim/scripts/start_vehicle.sh" \
            "$CAR" "$MODE"
    }

    wait_vehicle() {
        local car="$1"
        local deadline=$((SECONDS + 90))

        until grep -q "$car READY" "$TMP/$car.log"; do
            if (( SECONDS >= deadline )); then
                cat "$TMP/$car.log"
                echo "Vehicle readiness timeout"
                return 1
            fi
            sleep 1
        done

        echo "$car READY"
    }

    start_vehicle CAR-01 > "$TMP/CAR-01.log" 2>&1 &
    V1=$!
    wait_vehicle CAR-01

    start_vehicle CAR-02 > "$TMP/CAR-02.log" 2>&1 &
    V2=$!
    wait_vehicle CAR-02

    S1="$(python3 "$PHASE7/ueransim/scripts/discover_sessions.py" \
        --vehicle CAR-01 --mode "$MODE")"

    S2="$(python3 "$PHASE7/ueransim/scripts/discover_sessions.py" \
        --vehicle CAR-02 --mode "$MODE")"

    PROBE_IP="$(python3 -c \
        'import json,sys; print(json.load(sys.stdin)["safety"]["ip"])' \
        <<< "$S1")"

    PROBE_IF="$(python3 -c \
        'import json,sys; print(json.load(sys.stdin)["safety"]["interface"])' \
        <<< "$S1")"

    LOAD_IP="$(python3 -c \
        'import json,sys; print(json.load(sys.stdin)["telemetry"]["ip"])' \
        <<< "$S2")"

    echo "Probe: $PROBE_IP via $PROBE_IF"
    echo "Load source: $LOAD_IP"

    # Reject large clock disagreements before measurement.
    BEFORE="$(date +%s%3N)"
    REMOTE_TIME="$(remote 'date +%s%3N')"
    AFTER="$(date +%s%3N)"

    if (( REMOTE_TIME < BEFORE - 500 ||
          REMOTE_TIME > AFTER + 500 )); then
        echo "ERROR: clocks are not sufficiently synchronized"
        exit 1
    fi

    python3 qos/scripts/start_run.py \
        --run-id "$RUN" \
        --scenario "$SCENARIO" \
        --git-revision "$REV" \
        --repetition "$REP" \
        --ue-count 2 \
        --load-mbps "$LOAD" \
        --duration 120 \
        --warmup 30 \
        --delay 45 \
        --notes "Hyper-V; shared 10 Mbps bottleneck; automated batch"

    printf '%s\n' "$S1" > "$D/car01-sessions.json"
    printf '%s\n' "$S2" > "$D/car02-sessions.json"

    remote "cd ~/auto5g-phase8 &&
        cat > '$D/run.json.tmp' &&
        mv '$D/run.json.tmp' '$D/run.json'" \
        < "$D/run.json"

    PIDS=()

    timeout 240s python3 qos/scripts/ping_rtt.py \
        --run-dir "$D" \
        --target "$CORE" \
        --interface "$PROBE_IF" \
        --slice "$PROBE_SLICE" \
        --source-vm vm2 \
        --ue-id car01 \
        > "$D/ping-launcher.log" 2>&1 &
    PIDS+=("$!")

    timeout 240s python3 qos/scripts/http_rtt.py \
        --run-dir "$D" \
        --url "$EDGE" \
        --path /vehicles \
        --bind "$PROBE_IP" \
        --slice "$PROBE_SLICE" \
        --source-vm vm2 \
        --ue-id car01 \
        > "$D/http-launcher.log" 2>&1 &
    PIDS+=("$!")

    timeout 240s python3 qos/scripts/iperf_test.py \
        --run-dir "$D" \
        --server "$CORE" \
        --port 5201 \
        --bind "$PROBE_IP" \
        --mode udp \
        --bitrate 1M \
        --role probe \
        --slice "$PROBE_SLICE" \
        --source-vm vm2 \
        --ue-id car01 \
        > "$D/iperf-launcher.log" 2>&1 &
    PIDS+=("$!")

    if (( LOAD > 0 )); then
        timeout 240s python3 qos/scripts/iperf_test.py \
            --run-dir "$D" \
            --server "$CORE" \
            --port 5202 \
            --bind "$LOAD_IP" \
            --mode udp \
            --bitrate "${LOAD}M" \
            --role load \
            --slice "$LOAD_SLICE" \
            --source-vm vm2 \
            --ue-id car02 \
            > "$D/load-launcher.log" 2>&1 &
        PIDS+=("$!")
    fi

    timeout 240s python3 qos/scripts/resources.py \
        --run-dir "$D" \
        --source-vm vm2 \
        > "$D/resources-vm2-launcher.log" 2>&1 &
    PIDS+=("$!")

    wait_remote "$D/.core-started" 30

    python3 - "$D/run.json" "$GATE" <<'PY'
import json
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

with open(sys.argv[1]) as f:
    run = json.load(f)

start = datetime.fromisoformat(
    run["start_utc"].replace("Z", "+00:00")
)

release = start + timedelta(seconds=run["warmup_s"] + 2)

delay = (release - datetime.now(timezone.utc)).total_seconds()

if delay <= 0:
    raise SystemExit("Missed vehicle release time")

print("Scheduled release:", release.isoformat(), flush=True)

time.sleep(delay)

Path(sys.argv[2]).touch()

print("VEHICLES RELEASED", flush=True)
PY

    FAIL=0

    for PID in "${PIDS[@]}"; do
        wait "$PID" || FAIL=1
    done

    wait_remote "$D/.core-done" 60

    cp "$TMP"/CAR-*.log "$D/"

    sudo -n journalctl -k -b --no-pager |
        grep -Ei 'soft lockup|hard lockup|rcu.*stall|clocksource.*long readout' \
        > "$D/kernel-vm2.txt" || true

    scp -o ControlPath="$SOCK" -o BatchMode=yes \
        "$D"/probe-* \
        "$D"/monitor-host-vm2.* \
        "$D"/*.log \
        "$D"/car*-sessions.json \
        "$D"/kernel-vm2.txt \
        "$REMOTE:/home/projet/auto5g-phase8/$D/"

    if (( LOAD > 0 )); then
        scp -o ControlPath="$SOCK" -o BatchMode=yes \
            "$D"/load-* \
            "$REMOTE:/home/projet/auto5g-phase8/$D/"
    fi

    if (( FAIL )); then
        echo "FAILED: $RUN"
        exit 1
    fi

    echo "=== COMPLETED: $RUN ==="
)

for SPEC in "$@"; do
    run_one "$SPEC"
done

echo "=== RAN BATCH FINISHED ==="
