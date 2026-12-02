#!/usr/bin/env bash

set -euo pipefail

umask 077

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

CHART="$REPO_ROOT/5g-core/helm/free5gc"
VALUES="$REPO_ROOT/gitops/environments/baseline/values.yaml"

RENDERED="$(mktemp)"

trap 'rm -f "$RENDERED"' EXIT

echo "=========================================="
echo " AUTO5G EDGE - BASELINE CI VALIDATION"
echo "=========================================="

echo
echo "=== STEP 1: ENVIRONMENT VALIDATION ==="

command -v helm >/dev/null
command -v python3 >/dev/null

helm version --short
python3 --version

python3 -c "import yaml; print('PyYAML:', yaml.__version__)"

echo
echo "=== STEP 2: HELM LINT ==="

helm lint "$CHART" \
  --strict \
  -f "$VALUES"

echo
echo "=== STEP 3: HELM RENDERING ==="

helm template free5gc "$CHART" \
  --namespace free5gc \
  --skip-tests \
  -f "$VALUES" \
  > "$RENDERED"

echo "Helm rendering: PASS"

echo
echo "=== STEP 4: PYTHON VALIDATION ==="

python3 "$SCRIPT_DIR/validate-baseline.py" \
  "$RENDERED"

echo
echo "=========================================="
echo " ALL BASELINE CI CHECKS PASSED"
echo "=========================================="
