#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ $EUID -eq 0 ]]
for ns in auto5g-ran auto5g-edge; do
    [[ ! -e /run/netns/$ns ]] || { echo "Namespace existant: $ns"; exit 1; }
done
owned=""; inode=""
cleanup() {
    if [[ -n "$owned" && $(stat -Lc %i "/run/netns/$owned" 2>/dev/null) == "$inode" ]]; then
        ip netns del "$owned"
    fi
}
trap cleanup EXIT
for ns in auto5g-ran auto5g-edge; do
    ip netns add "$ns"
    owned="$ns"; inode=$(stat -Lc %i "/run/netns/$ns")
    for test in test_routing.sh test_vehicle_lifecycle.sh; do
        if "./ueransim/tests/$test"; then
            echo "FAIL: $test accepted existing $ns"; exit 1
        fi
        [[ $(stat -Lc %i "/run/netns/$ns") == "$inode" ]]
    done
    cleanup; owned=""
done
echo 'PASS: namespaces preexistants preserves'
