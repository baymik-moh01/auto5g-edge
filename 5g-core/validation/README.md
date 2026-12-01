# Auto5G Edge — Automated Baseline Validation

## Objective

Provide repeatable static configuration validation
for the Auto5G Edge baseline Helm chart.

The validator can be executed locally and reused
in the future GitHub Actions CI pipeline.

## Requirements

- Python 3
- PyYAML
- Helm 3.19.0

## Step 1 — Strict Helm lint

From the repository root:

    helm lint ./5g-core/helm/free5gc \
      --strict \
      -f gitops/environments/baseline/values.yaml

## Step 2 — Render the baseline

    helm template free5gc ./5g-core/helm/free5gc \
      --namespace free5gc \
      --skip-tests \
      -f gitops/environments/baseline/values.yaml \
      > /tmp/auto5g-rendered-baseline.yaml

## Step 3 — Run the validator

    python3 5g-core/validation/validate-baseline.py \
      /tmp/auto5g-rendered-baseline.yaml

## Validation coverage

The script checks:

- Kubernetes resource inventory.
- MongoDB persistence.
- AMF SCTP NodePort configuration.
- UPF headless Service.
- WebUI internal Service configuration.
- PLMN and network slice consistency.
- SMF single-UPF topology.
- DNN and UE subnet consistency.
- UPF gtp5g configuration.
- Explicit container image versions.
- Rendered certificate fixture consistency.

## Exit codes

0: All implemented checks passed.

1: At least one check failed or validation
could not be completed.

## Security

Rendered manifests contain upstream demonstration
Secrets and must not be committed to Git.

The validator does not print certificate or private
key contents.

Fixture consistency is not a comprehensive secret
scan or an independent upstream provenance check.

## Limitations

This validator does not replace Kubernetes API
validation or runtime integration testing.

The checks implemented here consolidate selected
Phase 2 validation requirements.

Their count is independent of the original
62 cumulative manual configuration checks.

This script is specifically designed for Baseline V1.
Future slicing and QoS environments will require
their own validation expectations.
