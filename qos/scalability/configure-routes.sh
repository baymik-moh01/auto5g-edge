#!/usr/bin/env bash
set -euo pipefail

for I in $(seq 1 "$1"); do

    ID=$(printf "%02d" "$I")

    for S in 0 1; do

        IF="car${ID}tun${S}"

        IP=$(ip -4 -o addr show dev "$IF" |
             awk '{print $4}' | cut -d/ -f1)

        TABLE=$((3000 + 2 * I + S))
        PRIO=$((1000 + 4 * I + 2 * S))

        test -n "$IP"

        if ! ip -4 rule show | grep -q "^${PRIO}:"; then
            ip route replace default dev "$IF" table "$TABLE"

            ip rule add priority "$((PRIO + 1))" \
                from "$IP/32" prohibit

            ip rule add priority "$PRIO" \
                from "$IP/32" lookup "$TABLE"
        fi

        ip route get 192.168.56.10 from "$IP"
    done
done
