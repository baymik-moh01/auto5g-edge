# Upstream Helm Chart Provenance

## Original source

Repository:
https://github.com/free5gc/free5gc-helm

Release tag: v4.2.2

Commit:
0d0b4b392bbb1b099acb9a1b37c39e0647ff6d4c

Original chart directory:
charts/free5gc

Chart version: 1.1.7

Network function image version: v4.2.2

## Local modifications

Exactly three upstream chart files were modified.

### 1. SMF ConfigMap template

Path:
charts/free5gc-smf/templates/smf-configmap.yaml

The default template was replaced with the upstream
single-UPF template:

charts/free5gc-smf/smf-configmap-single-upf.yaml

Purpose:
Support the baseline single-UPF architecture.

### 2. SMF default values

Path:
charts/free5gc-smf/values.yaml

The default values were replaced with the upstream
single-upf-values.yaml configuration.

The SMF image tag was aligned from v4.1.0 to v4.2.2.

Purpose:
Maintain consistency with the selected free5GC release.

### 3. WebUI Service template

Path:
charts/free5gc-webui/templates/webui-service.yaml

The nodePort field is now rendered conditionally,
depending on the selected Service type.

Purpose:
Allow the WebUI Service to use ClusterIP without
rendering an incompatible nodePort field.

## Configuration strategy

All other project-specific configuration changes
are maintained in the environment-specific values files.

The original upstream repository was not modified.

## Helm test hooks

Upstream test templates are retained but excluded
from deployment rendering using --skip-tests.

Some upstream tests contain incomplete connection
addresses and untagged BusyBox images.

Project-specific integration tests will be implemented
during the CI and runtime validation phases.

## Certificates and security

The certificate directory was compared with the original
upstream repository and no differences were found.

Upstream demonstration certificates and private keys
are publicly known and must not be trusted for production.

They are retained only for isolated laboratory compatibility.

Real subscriber credentials, production certificates,
kubeconfig files and rendered Secrets must not be committed.

## License

The original upstream license and existing copyright
notices must be preserved when redistributing this chart.

## Upstream formatting

The vendored chart contains inherited trailing whitespace
and blank lines at the end of some files.

These are intentionally preserved to maintain upstream
file integrity and minimize unnecessary modifications.

Project-owned files are checked separately for whitespace
errors.
