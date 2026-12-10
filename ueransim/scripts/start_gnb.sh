#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

MODE="${1:-baseline}"
UERANSIM_DIR="${UERANSIM_DIR:-$HOME/UERANSIM}"
GNB_BIN="$UERANSIM_DIR/build/nr-gnb"

case "$MODE" in
    baseline)
        CONFIG="$ROOT/ueransim/configs/gnb-baseline.yaml"
        ;;
    two-slices)
        CONFIG="$ROOT/ueransim/configs/gnb-two-slices.yaml"
        ;;
    *)
        echo "Usage: $0 [baseline|two-slices]"
        exit 1
        ;;
esac

if [[ ! -x "$GNB_BIN" ]]; then
    echo "Binaire introuvable : $GNB_BIN"
    exit 1
fi

if [[ ! -f "$CONFIG" ]]; then
    echo "Configuration introuvable : $CONFIG"
    exit 1
fi

echo "Starting gNB in $MODE mode"

exec "$GNB_BIN" -c "$CONFIG"
