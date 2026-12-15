#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

NS="auto5g-ran"
SCRIPTS="$ROOT/ueransim/scripts"
EDGE_URL="http://10.200.0.1:8000"
DEST="10.200.0.1"

if [[ $EUID -ne 0 ]]; then
    echo "Usage: sudo $0"
    exit 1
fi

exec 8>/run/auto5g-test-lab.lock
flock -n 8 || { echo "Un autre test utilise le laboratoire."; exit 1; }

ran() {
    ip netns exec "$NS" "$@"
}

routing() {
    ran python3 "$SCRIPTS/configure_routing.py" "$@"
}

check() {
    ran python3 "$SCRIPTS/check_routes.py" \
        --vehicle "$1" \
        --mode "$2" \
        --edge-url "$EDGE_URL"
}

cleanup() {
    [[ $(stat -Lc %i /run/netns/auto5g-ran 2>/dev/null) == "$RAN_ID" && $(stat -Lc %i /run/netns/auto5g-edge 2>/dev/null) == "$EDGE_ID" ]] || { echo "Namespaces modifies : nettoyage refuse" >&2; return 1; }
    routing cleanup --vehicle CAR-01 || true
    routing cleanup --vehicle CAR-02 || true
    "$ROOT/ueransim/tests/cleanup_lab.sh"
}

 # Refuser tout laboratoire preexistant.
"$ROOT/ueransim/tests/setup_lab.sh"
RAN_ID=$(stat -Lc %i /run/netns/auto5g-ran)
EDGE_ID=$(stat -Lc %i /run/netns/auto5g-edge)

trap cleanup EXIT

# Retirer le routage statique du laboratoire.
for priority in {100..107}; do
    ip -n "$NS" rule del priority "$priority"
done

for table in {1001..1004}; do
    ip -n "$NS" route flush table "$table"
done

echo
echo "[TEST 1] Mode two-slices"

for vehicle in CAR-01 CAR-02; do
    routing configure --vehicle "$vehicle" --mode two-slices
    check "$vehicle" two-slices
done

echo
echo "[TEST 2] Protection fail-closed"

for car in 1 2; do
    for slice in 0 1; do
        table=$((2001 + (car - 1) * 2 + slice))
        pool=$((61 - slice))
        source="10.${pool}.0.${car}"
        iface="car0${car}tun${slice}"

        ip -n "$NS" route del default table "$table"

        if ip -n "$NS" route get "$DEST" \
            from "$source" >/dev/null 2>&1; then
            echo "FAIL : fallback detecte pour $source"
            exit 1
        fi

        ip -n "$NS" route add default \
            dev "$iface" table "$table"

        echo "PASS : $source bloque sans sa route"
    done
done

echo
echo "[TEST 3] Nettoyage independant"

routing cleanup --vehicle CAR-01
check CAR-02 two-slices

routing cleanup --vehicle CAR-02

echo
echo "[TEST 4] Mode Baseline V1"

for car in 1 2; do
    ip -n "$NS" link set "car0${car}tun1" down

    routing configure \
        --vehicle "CAR-0${car}" --mode baseline

    check "CAR-0${car}" baseline
done

echo
echo "[TEST 5] Disparition des interfaces"

ip -n "$NS" link del car01tun0

routing cleanup --vehicle CAR-01

check CAR-02 baseline

routing cleanup --vehicle CAR-02

echo
echo "[TEST 6] Absence de regles residuelles"

if ip -n "$NS" -4 rule show |
    grep -Eq '^20[0-7]:'; then
    echo "FAIL : regles residuelles detectees"
    exit 1
fi

echo
echo "========================================"
echo "PASS : tous les tests de routage valides"
echo "========================================"
