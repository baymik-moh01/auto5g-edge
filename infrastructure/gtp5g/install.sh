#!/bin/bash
set -euo pipefail

GTP5G_VERSION="v0.9.16"
WORK_DIR="$HOME/auto5g-lab"

sudo apt-get update

sudo apt-get install -y \
  git \
  build-essential \
  libmnl-dev \
  linux-headers-"$(uname -r)" \
  lksctp-tools

mkdir -p "$WORK_DIR"

if [ ! -d "$WORK_DIR/gtp5g/.git" ]; then
  git clone https://github.com/free5gc/gtp5g.git \
    "$WORK_DIR/gtp5g"
fi

cd "$WORK_DIR/gtp5g"

git fetch --tags
git checkout "$GTP5G_VERSION"

make clean
make -j2

sudo make install
sudo depmod -a
sudo modprobe gtp5g
sudo modprobe sctp

echo "sctp" | sudo tee /etc/modules-load.d/auto5g.conf

modinfo gtp5g
lsmod | grep -E 'gtp5g|sctp'
