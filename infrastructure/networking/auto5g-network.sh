#!/bin/bash
set -euo pipefail

# Preserve Pod source IPs when communicating with the RAN VM.
iptables -w -t nat -C POSTROUTING \
  -s 10.42.0.0/24 \
  -d 192.168.56.20/32 \
  -o enp0s8 \
  -j ACCEPT 2>/dev/null || \
iptables -w -t nat -I POSTROUTING 1 \
  -s 10.42.0.0/24 \
  -d 192.168.56.20/32 \
  -o enp0s8 \
  -j ACCEPT
