#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPTS="$ROOT/ueransim/scripts"

VEHICLE="${1:-}"
MODE="${2:-baseline}"

case "$VEHICLE" in
    CAR-01) CAR="car01" ;;
    CAR-02) CAR="car02" ;;
    *)
        echo "Usage: $0 CAR-01|CAR-02 [baseline|two-slices]"
        exit 1
        ;;
esac

case "$MODE" in
    baseline|two-slices) ;;
    *)
        echo "Mode invalide : $MODE"
        exit 1
        ;;
esac

if [[ $EUID -ne 0 ]]; then
    echo "Execution avec sudo requise."
    exit 1
fi

USER_HOME="$(getent passwd "${SUDO_USER:-root}" | cut -d: -f6)"

UERANSIM_DIR="${UERANSIM_DIR:-$USER_HOME/UERANSIM}"
UE_BIN="$UERANSIM_DIR/build/nr-ue"
PYTHON="${PYTHON_BIN:-$ROOT/.venv/bin/python}"

CONFIG="$ROOT/ueransim/private/ue-${CAR}-${MODE}.yaml"

EDGE_URL="${EDGE_URL:-}"
SESSION_TIMEOUT="${SESSION_TIMEOUT:-60}"

if [[ -z "$EDGE_URL" ]]; then
    echo "La variable EDGE_URL est obligatoire."
    exit 1
fi

if [[ ! -x "$UE_BIN" || ! -x "$PYTHON" ]]; then
    echo "Binaire UERANSIM ou Python introuvable."
    exit 1
fi

if [[ ! -f "$CONFIG" ]]; then
    echo "Configuration privee manquante : $CONFIG"
    exit 1
fi

# Empecher deux lancements du meme vehicule.
NS_ID="$(stat -Lc %i /proc/self/ns/net)"
RUN_DIR="/run/auto5g/$NS_ID"

mkdir -p "$RUN_DIR"
chmod 700 "$RUN_DIR"

exec 9>"$RUN_DIR/$CAR.lock"

if ! flock -n 9; then
    echo "$VEHICLE est deja en cours de lancement."
    exit 1
fi

UE_PID=""
AGENT_PID=""
ROUTING_CONFIGURED=0

cleanup() {
    trap - EXIT
    trap '' INT TERM

    echo "Arret de $VEHICLE..."

    # 1. Arreter le trafic applicatif.
    if [[ -n "$AGENT_PID" ]]; then
        kill -TERM "$AGENT_PID" 2>/dev/null || true
        wait "$AGENT_PID" 2>/dev/null || true
    fi

    # 2. Nettoyer le routage avant de supprimer les TUN.
    if [[ "$ROUTING_CONFIGURED" -eq 1 ]]; then
        if ! python3 "$SCRIPTS/configure_routing.py" \
            cleanup --vehicle "$VEHICLE"; then
            echo "Attention : nettoyage du routage incomplet."
        fi
    fi

    # 3. Arreter UERANSIM.
    if [[ -n "$UE_PID" ]]; then
        kill -TERM "$UE_PID" 2>/dev/null || true
        wait "$UE_PID" 2>/dev/null || true
    fi

    echo "$VEHICLE arrete."
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Refuser les anciennes sessions encore presentes.
if ip -j link show | python3 -c '
import json, sys
prefix = sys.argv[1]
interfaces = json.load(sys.stdin)
sys.exit(0 if any(
    i["ifname"].startswith(prefix)
    for i in interfaces
) else 1)
' "${CAR}tun"; then
    echo "Des interfaces de $VEHICLE existent deja."
    exit 1
fi

echo "Starting $VEHICLE in $MODE mode"

"$UE_BIN" -c "$CONFIG" --no-routing-config 9>&- &
UE_PID=$!

# Attendre les sessions PDU.
DEADLINE=$((SECONDS + SESSION_TIMEOUT))

while true; do
    if ! kill -0 "$UE_PID" 2>/dev/null; then
        echo "UERANSIM s'est arrete prematurement."
        exit 1
    fi

    if SESSIONS="$(python3 "$SCRIPTS/discover_sessions.py" \
        --vehicle "$VEHICLE" \
        --mode "$MODE" 2>/dev/null)"; then
        break
    fi

    if (( SECONDS >= DEADLINE )); then
        echo "Timeout : sessions PDU indisponibles."
        exit 1
    fi

    sleep 1
done

echo "$SESSIONS"

# Configurer le routage.
python3 "$SCRIPTS/configure_routing.py" configure \
    --vehicle "$VEHICLE" \
    --mode "$MODE"

ROUTING_CONFIGURED=1

# Extraire les adresses attribuees.
TELEMETRY_IP="$(python3 -c \
    'import json,sys; print(json.load(sys.stdin)["telemetry"]["ip"])' \
    <<< "$SESSIONS")"

SAFETY_IP="$(python3 -c \
    'import json,sys; print(json.load(sys.stdin)["safety"]["ip"])' \
    <<< "$SESSIONS")"

# Verifier le chemin reseau effectif.
python3 "$SCRIPTS/check_routes.py" \
    --vehicle "$VEHICLE" \
    --mode "$MODE" \
    --edge-url "$EDGE_URL"

# Verifier Edge via chaque adresse source.
for SOURCE_IP in $(printf '%s\n' "$TELEMETRY_IP" "$SAFETY_IP" | sort -u); do
    echo "Testing Edge from $SOURCE_IP"

    curl --noproxy '*' --fail --silent --show-error \
        --interface "$SOURCE_IP" \
        --connect-timeout 3 \
        --max-time 5 \
        "${EDGE_URL%/}/health"

    echo
done

# Demarrer l'agent.
cd "$ROOT"

"$PYTHON" vehicles/src/agent.py \
    --vehicle "$VEHICLE" \
    --edge-url "$EDGE_URL" \
    --telemetry-ip "$TELEMETRY_IP" \
    --safety-ip "$SAFETY_IP" 9>&- &

AGENT_PID=$!

# Arreter l'ensemble si l'un des processus se termine.
if wait -n "$UE_PID" "$AGENT_PID"; then
    echo "Un processus s'est termine de maniere inattendue."
else
    echo "Un processus s'est termine avec une erreur."
fi

exit 1
