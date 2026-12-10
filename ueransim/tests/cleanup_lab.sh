#!/usr/bin/env bash
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Usage: sudo $0"
    exit 1
fi

for ns in auto5g-ran auto5g-edge; do
    if ip netns list | awk '{print $1}' | grep -Fxq "$ns"; then

        if [[ -n "$(ip netns pids "$ns")" ]]; then
            echo "Des processus utilisent encore $ns."
            echo "Arrête-les avant le nettoyage."
            exit 1
        fi

        ip netns del "$ns"
        echo "Namespace $ns supprimé."
    fi
done
