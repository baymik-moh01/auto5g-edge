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

## Reusable CI validation script

Phase 3 introduces a Bash wrapper that combines
environment verification, Helm lint, rendering
and Python validation.

From the repository root:

    ./5g-core/validation/validate-baseline.sh

The script can also be executed from another
working directory using its absolute path.

Python dependencies are pinned in:

    5g-core/validation/requirements.txt

Tested environment:

- Helm v3.19.0
- Python 3.14.4
- PyYAML 6.0.3

The script creates a temporary rendered manifest
with restrictive permissions and removes it
automatically when execution exits.

GitHub Actions executes the same script.

Positive validation:

- 48/48 checks passed.
- Exit code 0.

Negative validation:

- MongoDB storage changed from 6Gi to 8Gi.
- 47/48 checks passed.
- Exit code 1.
- GitHub Actions correctly reported failure.

The original baseline configuration remains unchanged.

Additional documentation:

- docs/ci-pipeline.md
- docs/ci-validation-results.md
- docs/phase-3-reproduction-guide.md
