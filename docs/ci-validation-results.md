# Auto5G Edge — CI Validation Results

## 1. Objective

Record the results of the local and remote
continuous integration validation procedures.

## 2. Local environment

- Helm: v3.19.0
- Python: 3.14.4
- PyYAML: 6.0.3
- Development environment: WSL Ubuntu

## 3. Local validation

| Test | Result |
|---|---|
| Bash syntax | PASS |
| Environment verification | PASS |
| Strict Helm lint | PASS |
| Helm rendering | PASS |
| Python validation | 48/48 |
| Execution from repository root | PASS |
| Execution from /tmp | PASS |
| Exit code | 0 |

The reusable Bash script is independent of the
current working directory.

## 4. Initial positive CI test

Commit: cad2329

Branch: feature/5g-core-ci

Trigger: push

Execution duration: 25 seconds.

| Test | Result |
|---|---|
| Repository checkout | PASS |
| Python setup | PASS |
| Helm setup | PASS |
| Dependency installation | PASS |
| Bash syntax | PASS |
| Helm lint | PASS |
| Helm rendering | PASS |
| Resource inventory | 57/57 |
| Python validator | 48/48 |

Final result: SUCCESS.

A Node.js 20 deprecation warning was reported
for azure/setup-helm@v4.

## 5. Updated positive CI test

Commit: 26b7b9e

Modification:

azure/setup-helm@v4 -> azure/setup-helm@v5

The Helm binary version remained v3.19.0.

| Test | Result |
|---|---|
| Updated action | PASS |
| Environment setup | PASS |
| Helm lint | PASS |
| Helm rendering | PASS |
| Python validator | 48/48 |
| Previous Node.js warning | No longer observed |

Final result: SUCCESS.

## 6. Negative CI test

Commit: 96b70c5

Branch: test/ci-invalid-baseline

The MongoDB storage capacity was intentionally
changed from 6Gi to 8Gi.

The modification was isolated on a temporary
test branch.

No deployment was performed.

| Test | Result |
|---|---|
| Environment setup | PASS |
| Helm lint | PASS |
| Helm rendering | PASS |
| Resource inventory | 57/57 |
| MongoDB storage validation | FAIL |
| Remaining Python checks | 47/47 |
| Total checks | 48 |
| Passed | 47 |
| Failed | 1 |
| Exit code | 1 |

Expected failure:

    [FAIL] MongoDB storage capacity: 6Gi

Observed final message:

    BASELINE VALIDATION FAILED

GitHub Actions reported:

    Error: Process completed with exit code 1.

The negative test successfully demonstrated
project-specific configuration error detection.

## 7. Pull request validation

Pull request: #3

Source branch: test/ci-invalid-baseline

Target branch: main

Both the push and pull request CI checks failed
as expected.

The pull request demonstrated that CI executes
for both configured event types.

## 8. Branch protection assessment

The classic branch protection rule was configured.

GitHub explicitly displayed:

Not enforced.

The subscription limitation prevents automatic
merge blocking on the current private repository.

The invalid configuration was not merged into main.

A manual pull request review policy was selected.

## 9. Test branch cleanup

The remote test branch was deleted.

Git initially refused safe local deletion because
the test commit was intentionally not merged.

The branch difference was inspected.

The only difference was:

    size: 6Gi -> size: 8Gi

After verification, the local test branch
was force-deleted.

## 10. Final regression validation

The valid feature/5g-core-ci branch was restored.

The original MongoDB storage capacity is 6Gi.

The Helm chart and baseline values were compared
against main and no differences were found.

| Test | Result |
|---|---|
| Helm chart unchanged | PASS |
| Baseline configuration unchanged | PASS |
| Strict Helm lint | PASS |
| Helm rendering | PASS |
| Python validator | 48/48 |
| Exit code | 0 |
| Working tree | Clean |

## 11. Final assessment

Continuous integration is functional.

The positive and negative remote tests demonstrate
that valid configurations are accepted and the
tested invalid configuration is rejected.

Automatic merge protection is not enforced.

Runtime deployment has not been performed.

## Task 3.11 — Path filtering validation

Date: 5 December 2026

Branch: feature/ci-path-filtering

| Test | Commit | Observed result |
|---|---|---|
| Local workflow validation | Before commit | 7/7 passed |
| Local baseline regression | Before commit | 48/48 passed |
| Workflow modification | 6e4d61a | CI passed in 26 seconds |
| Unrelated UERANSIM change | d897074 | No CI run observed |
| Relevant 5G Core change | f6b361b | CI passed in 28 seconds |
| Temporary file cleanup | 21bd815 | CI passed |
| Pull request validation | PR #6 | Two successful checks |

Both temporary test files were removed.

The free5GC configuration and validation logic remain
unchanged.

The experiment confirms that unrelated push events
can be excluded without removing systematic pull
request validation.
