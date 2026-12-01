#!/bin/bash
set -euo pipefail

K3S_VERSION="v1.34.13+k3s1"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

sudo install -d -m 755 /etc/rancher/k3s

sudo install -m 600 \
  "$SCRIPT_DIR/config.yaml" \
  /etc/rancher/k3s/config.yaml

sudo install -m 644 \
  "$SCRIPT_DIR/resolv.conf" \
  /etc/rancher/k3s/resolv.conf

INSTALLER="$(mktemp)"
trap 'rm -f "$INSTALLER"' EXIT

curl -fsSL https://get.k3s.io -o "$INSTALLER"

sudo env INSTALL_K3S_VERSION="$K3S_VERSION" sh "$INSTALLER"

sudo systemctl is-active k3s
sudo k3s kubectl get nodes
