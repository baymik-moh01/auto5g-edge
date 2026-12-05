# Auto5G Edge — Phase 3 Reproduction Guide

## 1. Objective

Reproduce the continuous integration environment
used to validate the free5GC baseline configuration.

Phase 3 does not deploy the 5G Core.

## 2. Prerequisites

- Completed Phase 2.
- Access to the Auto5G Edge GitHub repository.
- Git and Bash.
- Helm v3.19.0.
- Python 3.14.4.
- PyYAML 6.0.3.
- GitHub Actions enabled.

VM1 and VM2 are not required for static CI validation.

## 3. Obtain the validated CI implementation

Clone the project into a separate workspace:

    git clone git@github.com:baymik-moh01/auto5g-edge.git \
      auto5g-phase3

    cd auto5g-phase3

For the exact tested CI implementation:

    git checkout --detach \
      26b7b9ec7a13ffa914a63014cc5e856a16bbee6f

Use the authorized SSH alias if required.

## 4. Repository structure

    .github/workflows/5g-core-ci.yaml
    5g-core/validation/requirements.txt
    5g-core/validation/validate-baseline.sh
    5g-core/validation/validate-baseline.py
    5g-core/helm/free5gc/
    gitops/environments/baseline/values.yaml

## 5. Prepare the local environment

Verify the installed tools:

    helm version --short

    python3 --version

    python3 -c "import yaml; print(yaml.__version__)"

If the Python dependency is missing, prepare
an isolated Python virtual environment:

    python3 -m venv /tmp/auto5g-ci-venv

    source /tmp/auto5g-ci-venv/bin/activate

    python -m pip install \
      -r 5g-core/validation/requirements.txt

Use the selected Python and Helm versions
to reproduce the tested environment.

## 6. Validate the Bash script

    bash -n 5g-core/validation/validate-baseline.sh

Verify the executable permission:

    git ls-files --stage \
      5g-core/validation/validate-baseline.sh

Expected Git mode: 100755.

## 7. Reproduce local positive validation

    ./5g-core/validation/validate-baseline.sh

    echo "Exit code: $?"

Expected result:

    Passed: 48
    Failed: 0
    Total: 48
    BASELINE VALIDATION PASSED
    ALL BASELINE CI CHECKS PASSED

Expected exit code: 0.

## 8. Verify portability

    REPO_ROOT="$(pwd)"

    (
      cd /tmp
      "$REPO_ROOT/5g-core/validation/validate-baseline.sh"
    )

Expected: all 48 checks pass.

## 9. Reproduce the positive remote CI test

Create a dedicated reproduction branch:

    git switch -c test/phase3-positive

An empty commit can trigger the workflow without
changing the validated configuration:

    git commit --allow-empty \
      -m "test(ci): reproduce positive validation"

    git push -u origin test/phase3-positive

Open the repository Actions page.

Select the 5G Core CI workflow execution.

Verify that the job succeeds with 48/48 checks.

Only execute remote tests in a repository where
you have authorization to create test branches.

## 10. Reproduce the negative test

Create a separate test branch:

    git switch -c test/phase3-negative

Modify the MongoDB storage capacity:

    python3 - <<'PY'
    from pathlib import Path
    import yaml

    path = Path(
        "gitops/environments/baseline/values.yaml"
    )

    content = path.read_text()
    config = yaml.safe_load(content)

    assert config["mongodb"]["persistence"]["size"] == "6Gi"
    assert content.count("size: 6Gi") == 1

    path.write_text(
        content.replace("size: 6Gi", "size: 8Gi", 1)
    )
    PY

When executing the Python heredoc above, remove
the documentation indentation from every line.

Review the difference:

    git diff

Only the MongoDB storage capacity should change.

Execute the local validator:

    ./5g-core/validation/validate-baseline.sh

    echo "Exit code: $?"

Expected results:

    Passed: 47
    Failed: 1
    Total: 48
    BASELINE VALIDATION FAILED

Expected exit code: 1.

Commit and push:

    git add gitops/environments/baseline/values.yaml

    git commit -m "test(ci): reproduce invalid storage rejection"

    git push -u origin test/phase3-negative

The remote GitHub Actions execution should fail.

Never merge this negative test branch.

## 11. Pull request validation

Create a test pull request targeting main.

Confirm that the pull request event triggers CI.

Verify the failed validation check.

Close the pull request without merging.

## 12. Branch protection

Navigate to:

Repository Settings -> Branches

Configure a classic branch protection rule
for main.

Required settings:

- Pull request before merging.
- One approval.
- Dismiss stale approvals.
- Required status checks.
- Validate 5G Core Baseline status check.
- Up-to-date branches.
- Conversation resolution.
- No administrator bypass.
- No force pushes or branch deletions.

Verify the actual enforcement status.

If GitHub displays Not enforced, document the
subscription limitation and follow the manual
merge policy described in docs/ci-pipeline.md.

Do not claim automatic merge protection unless
enforcement is confirmed.

## 13. Cleanup

Close any reproduction pull requests without merging.

Return to the valid positive reproduction branch:

    git switch test/phase3-positive

Inspect the negative branch:

    git log --oneline \
      test/phase3-positive..test/phase3-negative

    git diff \
      test/phase3-positive..test/phase3-negative

Confirm that the negative branch contains only
the intentional storage modification.

Delete the remote negative branch:

    git push origin --delete test/phase3-negative

Delete the local negative branch:

    git branch -D test/phase3-negative

The force deletion is intentional because the
test commit must never be merged.

## 14. Final validation

    ./5g-core/validation/validate-baseline.sh

    git status

Expected:

- MongoDB storage: 6Gi.
- Automated validation: 48/48.
- Exit code: 0.
- Clean working tree.

Return to main and remove the positive reproduction
branch when it is no longer needed.

## 15. Acceptance criteria

- Local validation succeeds.
- Remote positive CI test succeeds.
- Negative CI test fails for the expected reason.
- Push and pull request triggers work.
- Original baseline configuration is preserved.
- Branch protection limitations are documented.
- No 5G Core deployment occurs.

## 16. Next phase

Argo CD installation and GitOps deployment
of the validated free5GC baseline.

## Task 3.11 — Optimized CI reproduction

The original Phase 3 merge commit reproduces the
historical unfiltered CI implementation.

The optimized implementation introduces push path
filtering through commit 6e4d61a.

To reproduce the optimized behavior:

1. Use a dedicated test branch containing the updated workflow.
2. Push a change to the workflow and verify CI execution.
3. Push an unrelated temporary file under ueransim/.
4. Verify that no 5G Core CI run is created for that push.
5. Push a temporary file under 5g-core/.
6. Verify that CI executes successfully.
7. Remove both temporary files.
8. Create a pull request targeting main.
9. Verify that pull request CI executes successfully.

Perform the push filtering experiments before opening
the pull request to isolate push event behavior.

Never merge temporary test files into main.
