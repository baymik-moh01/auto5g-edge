# free5GC Helm Configuration

## Purpose

This directory contains the customized free5GC Helm chart
used by Auto5G Edge.

The chart is vendored locally to ensure a controlled
upstream version.

## Prerequisites

- Helm 3.19.0
- Kubernetes v1.34.13+k3s1
- Python 3 with PyYAML 6.0.1
- K3s local-path StorageClass
- gtp5g kernel module
- SCTP kernel support
- IPv4 forwarding
- Kubelet authorization for net.ipv4.ip_forward

## Chart location

5g-core/helm/free5gc

## Baseline values location

gitops/environments/baseline/values.yaml

## Validate the Helm chart

Execute from the repository root:

    helm lint ./5g-core/helm/free5gc \
      --strict \
      -f gitops/environments/baseline/values.yaml

## Render baseline manifests

    helm template free5gc ./5g-core/helm/free5gc \
      --namespace free5gc \
      --skip-tests \
      -f gitops/environments/baseline/values.yaml \
      > /tmp/auto5g-rendered-baseline.yaml

Rendered manifests contain upstream demonstration
TLS Secrets and must not be committed to Git.

## Preliminary Kubernetes API validation

Before the target namespace exists, render temporarily
using the default namespace:

    helm template free5gc ./5g-core/helm/free5gc \
      --namespace default \
      --skip-tests \
      -f gitops/environments/baseline/values.yaml \
      > /tmp/auto5g-dry-run.yaml

    kubectl apply \
      --dry-run=server \
      --validate=strict \
      -n default \
      -f /tmp/auto5g-dry-run.yaml

Run the API validation against the intended K3s cluster.

This operation does not persist Kubernetes resources.

It validates Kubernetes API compatibility but does not
guarantee successful scheduling, startup or connectivity.

## Deployment strategy

The first actual deployment must be managed by Argo CD.

- Release name: free5gc
- Namespace: free5gc
- Environment: baseline
- Helm test hooks: excluded

Argo CD must be configured to use the baseline values
and skip upstream Helm tests.

Do not manually install the chart using helm install.

## Upstream provenance

See UPSTREAM.md for the original repository, version,
commit and local modifications.
