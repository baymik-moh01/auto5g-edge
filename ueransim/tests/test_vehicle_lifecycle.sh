#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

RAN="auto5g-ran"
EDGE="auto5g-edge"
PYTHON="$ROOT/.venv/bin/python"
EDGE_URL="http://10.200.0.1:8000"

if [[ $EUID -ne 0 ]]; then
    echo "Usage: sudo $0"
    exit 1
fi

if [[ ! -x "$PYTHON" ]]; then
    echo "Environnement Python introuvable."
    exit 1
fi

exec 8>/run/auto5g-test-lab.lock
flock -n 8 || { echo "Un autre test utilise le laboratoire."; exit 1; }

TMP="$(mktemp -d)"
# Le faux UE ne lit pas le profil : aucun secret ni profil reel requis.
printf '%s\n' '# Mock UE only; not a real subscriber profile' 'mock: true' > "$TMP/dummy-ue.yaml"
chmod 600 "$TMP/dummy-ue.yaml"
chmod 755 "$TMP"
cat > "$TMP/agent-python" <<'WRAPPER'
#!/usr/bin/env bash
set -euo pipefail
printf 'Agent actual uid: %s\n' "$(id -u)"
[[ $(id -u) -ne 0 ]]
exec "$REAL_AGENT_PYTHON" "$@"
WRAPPER
chmod 755 "$TMP/agent-python"
API_PID=""
LAUNCH_PID=""
LAB_CREATED=0

cleanup() {
    if [[ -n "$LAUNCH_PID" ]]; then
        kill -TERM "$LAUNCH_PID" 2>/dev/null || true
        wait "$LAUNCH_PID" 2>/dev/null || true
    fi
    if [[ -n "$API_PID" ]]; then
        kill -TERM "$API_PID" 2>/dev/null || true
        wait "$API_PID" 2>/dev/null || true
    fi

    if [[ "$LAB_CREATED" -eq 1 ]] && [[ $(stat -Lc %i /run/netns/auto5g-ran 2>/dev/null) == "$RAN_ID" && $(stat -Lc %i /run/netns/auto5g-edge 2>/dev/null) == "$EDGE_ID" ]]; then
        ip netns exec "$RAN" \
            python3 ueransim/scripts/configure_routing.py \
            cleanup --vehicle CAR-01 || true

        ./ueransim/tests/cleanup_lab.sh || true
    fi

    rm -rf "$TMP"
}

trap cleanup EXIT

./ueransim/tests/setup_lab.sh
LAB_CREATED=1
RAN_ID=$(stat -Lc %i /run/netns/auto5g-ran)
EDGE_ID=$(stat -Lc %i /run/netns/auto5g-edge)

# Retirer les anciennes regles statiques.
for priority in {100..107}; do
    ip -n "$RAN" rule del priority "$priority"
done

for table in {1001..1004}; do
    ip -n "$RAN" route flush table "$table"
done

# Retirer les interfaces CAR-01.
# Le faux UE les recreera au demarrage.
ip -n "$RAN" link del car01tun0
ip -n "$RAN" link del car01tun1

mkdir -p "$TMP/build"

cat > "$TMP/build/nr-ue" <<'MOCK'
#!/usr/bin/env bash
set -euo pipefail

cleanup() {
    ip link del car01tun0 2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 0' INT TERM

ip link add car01tun0 type veth \
    peer name edge-tel0 netns auto5g-edge

ip addr add 10.61.0.1/32 dev car01tun0
ip link set car01tun0 up

ip -n auto5g-edge addr add \
    10.61.0.254/32 dev edge-tel0

ip -n auto5g-edge link set edge-tel0 up

ip -n auto5g-edge route replace \
    10.61.0.1/32 dev edge-tel0

echo "Mock UE: session PDU disponible"

while true; do
    sleep 1
done
MOCK

chmod +x "$TMP/build/nr-ue"

# Lancer la Mock API.
ip netns exec "$EDGE" "$PYTHON" \
    -m uvicorn vehicles.mocks.mock_api:app \
    --host 10.200.0.1 --port 8000 \
    > "$TMP/api.log" 2>&1 &

API_PID=$!

READY=0

for attempt in {1..20}; do
    if ip netns exec "$EDGE" \
        curl --noproxy '*' -fsS \
        "$EDGE_URL/health" >/dev/null 2>&1; then
        READY=1
        break
    fi

    sleep 1
done

if [[ "$READY" -ne 1 ]]; then
    cat "$TMP/api.log"
    echo "FAIL : Mock API indisponible"
    exit 1
fi

echo "[TEST 1] Lancement du vehicule"

STATUS=0

ip netns exec "$RAN" env \
    UERANSIM_DIR="$TMP" \
    UE_CONFIG="$TMP/dummy-ue.yaml" \
    PYTHON_BIN="$TMP/agent-python" \
    REAL_AGENT_PYTHON="$PYTHON" \
    EDGE_URL="$EDGE_URL" \
    SESSION_TIMEOUT=10 \
    timeout --kill-after=25s -s TERM 15s \
    ./ueransim/scripts/start_vehicle.sh \
    CAR-01 baseline \
    > "$TMP/vehicle.log" 2>&1 || STATUS=$?

cat "$TMP/vehicle.log"

if [[ "$STATUS" -ne 124 ]]; then
    echo "FAIL : arret premature, code $STATUS"
    exit 1
fi

grep -Eq "^Agent actual uid: [1-9][0-9]*$" "$TMP/vehicle.log"
echo "[TEST 2] Communication applicative"

"$PYTHON" - "$TMP/vehicle.log" <<'PY'
import ast
import sys
from pathlib import Path

lines = Path(sys.argv[1]).read_text().splitlines()

stats = [
    ast.literal_eval(line.split(" | ", 1)[1])
    for line in lines
    if " | {'telemetry_ok':" in line
]

assert stats, "Aucun compteur applicatif"

last = stats[-1]

assert last["telemetry_ok"] > 0
assert last["safety_ok"] > 0
assert last["telemetry_err"] == 0
assert last["safety_err"] == 0

print("PASS : communications applicatives sans erreur")
PY

echo "[TEST 3] Nettoyage automatique"

if ip -n "$RAN" link show car01tun0 >/dev/null 2>&1; then
    echo "FAIL : interface residuelle"
    exit 1
fi

if ip -n "$RAN" -4 rule show | grep -Eq '^20[0-3]:'; then
    echo "FAIL : regles residuelles"
    exit 1
fi

echo "PASS : interface et regles supprimees"

echo
echo "========================================"
echo "PASS : cycle de vie du vehicule valide"
echo "========================================"

# Reuse the owned lab and API for the synchronization scenarios.
start_gated() {
    local scenario="$1" seconds="$2"
    GATE="$TMP/$scenario.signal"
    LOG="$TMP/$scenario.log"
    ip netns exec "$RAN" env \
        UERANSIM_DIR="$TMP" UE_CONFIG="$TMP/dummy-ue.yaml" \
        PYTHON_BIN="$TMP/agent-python" REAL_AGENT_PYTHON="$PYTHON" \
        EDGE_URL="$EDGE_URL" SESSION_TIMEOUT=10 \
        START_GATE="$GATE" GATE_TIMEOUT="$seconds" \
        timeout --foreground --preserve-status --kill-after=25s -s TERM 30s \
        ./ueransim/scripts/start_vehicle.sh CAR-01 baseline > "$LOG" 2>&1 &
    LAUNCH_PID=$!
}

wait_log() {
    local pattern="$1" deadline=$((SECONDS + 15))
    until grep -q "$pattern" "$LOG"; do
        if ! kill -0 "$LAUNCH_PID" 2>/dev/null || (( SECONDS >= deadline )); then
            cat "$LOG"
            echo "FAIL: missing $pattern" >&2
            return 1
        fi
        sleep 0.1
    done
}

assert_clean() {
    ! ip -n "$RAN" link show car01tun0 >/dev/null 2>&1 || return 1
    ! ip -n "$RAN" -4 rule show | grep -Eq '^20[0-3]:' || return 1
    [[ ! -e "/run/auto5g/$RAN_ID/car-01-routing.json" ]]
}

finish_gated() {
    local expected="$1" status=0
    wait "$LAUNCH_PID" || status=$?
    LAUNCH_PID=""
    cat "$LOG"
    [[ "$status" -eq "$expected" ]]
    assert_clean
}

echo '[TEST 4] Gate release'
start_gated release 15
wait_log 'CAR-01 READY'
sleep 0.5
! grep -q 'Agent actual uid:' "$LOG" || exit 1
touch "$GATE"
wait_log 'CAR-01 START'
wait_log 'Agent actual uid:'
wait_log 'telemetry_ok'
kill -TERM "$LAUNCH_PID"
finish_gated 143

echo '[TEST 5] Gate timeout'
start_gated expiration 3
wait_log 'CAR-01 READY'
finish_gated 1
grep -q 'synchronization timeout' "$LOG"
! grep -q 'Agent actual uid:' "$LOG" || exit 1

echo '[TEST 6] SIGTERM while waiting'
start_gated interrupted 15
wait_log 'CAR-01 READY'
kill -TERM "$LAUNCH_PID"
finish_gated 143
! grep -q 'Agent actual uid:' "$LOG" || exit 1

echo 'PASS: gate release, timeout and interrupted cleanup'
