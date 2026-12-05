# Auto5G Edge — Continuous Integration

## 1. Objective

Automate the validation of the free5GC baseline
configuration before integration into the main branch.

The CI pipeline ensures that configuration changes
are checked consistently in an independent environment.

## 2. Architecture

Developer
  -> Feature branch
  -> Git push or pull request
  -> GitHub Actions
  -> Environment preparation
  -> Helm lint
  -> Helm rendering
  -> Python validation
  -> CI result
  -> Manual review and merge authorization

Continuous deployment is not implemented in Phase 3.

## 3. Technologies

- GitHub Actions
- GitHub-hosted Ubuntu 24.04 runner
- Helm v3.19.0
- Python 3.14.4
- PyYAML 6.0.3
- Bash
- Git

The CI pipeline does not require access to VM1 or VM2.

## 4. Workflow configuration

Workflow file:

.github/workflows/5g-core-ci.yaml

Workflow name:

5G Core CI

Job name:

Validate 5G Core Baseline

Execution timeout: 10 minutes.

## 5. Workflow triggers

- Push to any branch.
- Pull request targeting main.
- Manual workflow dispatch.

Manual dispatch becomes available when the workflow
exists on the default branch.

Push and pull request events may trigger separate
executions for the same proposed changes.

## 6. GitHub Actions dependencies

- actions/checkout@v6
- actions/setup-python@v6
- azure/setup-helm@v5

Helm binary version: v3.19.0.

Action major-version tags are currently used.
Immutable commit SHA pinning remains a possible
future supply-chain security improvement.

## 7. Pipeline stages

### Checkout

Retrieve the Git revision associated with the event.

### Python setup

Install the selected Python version.

### Helm setup

Install Helm v3.19.0.

### Python dependencies

Install PyYAML using the pinned requirements file:

5g-core/validation/requirements.txt

### Bash syntax validation

Verify the reusable Bash script using bash -n.

### Baseline validation

Execute:

    ./5g-core/validation/validate-baseline.sh

## 8. Reusable validation architecture

The Bash script performs:

1. Environment verification.
2. Strict Helm lint.
3. Helm template rendering.
4. Execution of the Python validator.

The Python validator performs 48 baseline checks.

Local developers and GitHub Actions use the same
validation procedure.

The script dynamically determines the repository
location and can be executed from another directory.

## 9. Failure handling

The Bash script uses:

    set -euo pipefail

A failing validation command causes the script
to terminate with a nonzero exit code.

The Python validator returns:

- Exit code 0: validation successful.
- Exit code 1: validation failed.

GitHub Actions reports the job as failed when
the script returns a nonzero exit code.

## 10. Security

The workflow uses read-only repository permissions.

Checkout credentials are not persisted.

No Kubernetes credentials are required.

Rendered manifests are generated in temporary files
with restrictive permissions.

Temporary manifests are removed when the Bash
script exits.

Rendered manifests are not uploaded as CI artifacts.

The pipeline does not deploy resources.

## 11. Dependency maintenance

The initial workflow used azure/setup-helm@v4.

GitHub reported a Node.js 20 deprecation warning.

The action was upgraded to azure/setup-helm@v5.

The Helm binary remained at version v3.19.0.

The updated workflow passed all 48 validation checks
without the previous warning.

## 12. Merge protection limitation

A classic branch protection rule was configured
for the main branch.

The configuration includes:

- Pull requests before merging.
- One required approval.
- Dismissal of stale approvals.
- Required CI status checks.
- Up-to-date branches.
- Conversation resolution.
- No administrator bypass.
- No force pushes.
- No branch deletion.

However, GitHub reports the rule as Not enforced
under the current repository subscription.

Automatic merge prevention is therefore unavailable.

## 13. Manual merge policy

Until automatic protection becomes available:

1. All developers work on feature branches.
2. Changes are submitted through pull requests.
3. CI must pass for the latest proposed revision.
4. Another team member should review the changes.
5. Failed pull requests must not be merged.
6. The team leader coordinates final integration.
7. Direct pushes to main must be avoided.

This is a team policy, not an enforced
GitHub access-control mechanism.

## 14. Scope and limitations

CI performs static configuration validation.

It does not demonstrate:

- Network function startup.
- Kubernetes runtime behavior.
- UE registration.
- PDU session establishment.
- User-plane connectivity.
- QoS enforcement.
- Comprehensive security validation.

These tests belong to future deployment
and integration phases.

## CI optimization — Push path filtering

Implemented on 5 December 2026 as Task 3.11.

The original CI workflow executed on every branch push,
regardless of the modified component.

The optimized workflow uses the following push path filters:

- `5g-core/**`
- `gitops/environments/baseline/**`
- `.github/workflows/5g-core-ci.yaml`

Changes outside these paths no longer trigger the 5G Core
CI through push events.

Pull requests targeting main remain unfiltered.
Manual workflow dispatch remains available.

All six pipeline steps, security permissions, dependency
versions and 48 baseline validation checks remain unchanged.

Existing feature branches must integrate the updated
workflow from main to benefit from this optimization.

This section supersedes the original unfiltered push
trigger strategy described earlier in this document.
