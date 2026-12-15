#!/usr/bin/env bash
set -euo pipefail

RAN="auto5g-ran"
EDGE="auto5g-edge"

if [[ $EUID -ne 0 ]]; then
    echo "Usage: sudo $0"
    exit 1
fi

for ns in "$RAN" "$EDGE"; do
    if ip netns list | awk '{print $1}' | grep -Fxq "$ns"; then
        echo "Namespace $ns déjà existant."
        exit 1
    fi
done

CREATED=()
rollback() {
    local ns
    for ns in "${CREATED[@]}"; do
        ip netns del "$ns" || echo "Nettoyage incomplet : $ns" >&2
    done
}
trap rollback ERR
ip netns add "$RAN"
CREATED+=("$RAN")
ip netns add "$EDGE"
CREATED+=("$EDGE")

for ns in "$RAN" "$EDGE"; do
    ip -n "$ns" link set lo up
    ip netns exec "$ns" sysctl -qw net.ipv4.conf.all.rp_filter=2
    ip netns exec "$ns" sysctl -qw net.ipv4.conf.default.rp_filter=2
done

# Adresse commune de la Mock API
ip -n "$EDGE" addr add 10.200.0.1/32 dev lo

# Configuration des deux véhicules
for car in 1 2; do
    for slice in 0 1; do

        iface="car0${car}tun${slice}"
        table=$((1001 + (car - 1) * 2 + slice))
        priority=$((100 + (car - 1) * 4 + slice * 2))

        if [[ $slice -eq 0 ]]; then
            pool=61
            peer="edge-tel$((car - 1))"
        else
            pool=60
            peer="edge-safe$((car - 1))"
        fi

        src="10.${pool}.0.${car}"
        dst="10.${pool}.0.$((255 - car))"

        ip -n "$RAN" link add "$iface" type veth \
            peer name "$peer" netns "$EDGE"

        ip -n "$RAN" addr add "$src/32" dev "$iface"
        ip -n "$EDGE" addr add "$dst/32" dev "$peer"

        ip -n "$RAN" link set "$iface" up
        ip -n "$EDGE" link set "$peer" up

        # Policy-based routing
        ip -n "$RAN" rule add priority "$priority" \
            from "$src/32" lookup "$table"

        ip -n "$RAN" route add default \
            dev "$iface" table "$table"

        # Protection fail-closed
        ip -n "$RAN" rule add priority "$((priority + 1))" \
            from "$src/32" prohibit

        # Route retour
        ip -n "$EDGE" route add "$src/32" dev "$peer"

    done

    echo "CAR-0${car} : réseau configuré."
done

# Chemin Management
ip -n "$RAN" link add mgmt0 type veth \
    peer name edge-mgmt0 netns "$EDGE"

ip -n "$RAN" addr add 192.168.56.20/24 dev mgmt0
ip -n "$EDGE" addr add 192.168.56.10/24 dev edge-mgmt0

ip -n "$RAN" link set mgmt0 up
ip -n "$EDGE" link set edge-mgmt0 up

ip -n "$RAN" route add 10.200.0.1/32 \
    via 192.168.56.10 dev mgmt0

trap - ERR

echo "Laboratoire créé avec succès."
