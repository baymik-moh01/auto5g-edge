# Kubernetes Infrastructure

## Selected technologies

- K3s: v1.34.13+k3s1
- Container runtime: containerd 2.2.10-k3s1
- CNI: Flannel VXLAN
- Storage: local-path provisioner
- Helm: v3.19.0
- Datastore: SQLite

## Prerequisites

- Ubuntu Server.
- Static host-only IP address: 192.168.56.10.
- IP forwarding enabled.
- Swap disabled persistently.
- Internet connectivity.
- Required kernel modules installed.

## Installation

Run on the Core VM:

    bash install.sh

Install the networking service after K3s installation.

## Kubernetes access

    mkdir -p ~/.kube
    chmod 700 ~/.kube
    sudo cp /etc/rancher/k3s/k3s.yaml ~/.kube/config
    sudo chown "$(id -u):$(id -g)" ~/.kube/config
    chmod 600 ~/.kube/config
    export KUBECONFIG="$HOME/.kube/config"

Never commit kubeconfig files or cluster credentials.

## DNS configuration

The original CoreDNS upstream resolver was unreachable
from Kubernetes Pods.

A dedicated resolver configuration was introduced using
Google DNS and Cloudflare DNS.

## Validation

    kubectl get nodes
    kubectl get pods -A
    kubectl top nodes
    kubectl get storageclass

Traefik is disabled because it is not required for
the initial Auto5G Edge deployment.
