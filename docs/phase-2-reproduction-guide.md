# Auto5G Edge — Phase 2 Reproduction Guide

## 1. Objective

Prepare a customized free5GC Helm chart for the
Auto5G Edge private 5G network.

Phase 2 prepares and validates the configuration
without deploying the 5G Core.

The first deployment will be managed through Argo CD.

## 2. Prerequisites

Phase 1 infrastructure must be completed.

VM1:

- Ubuntu Server
- 12 GiB RAM
- 4 virtual CPUs
- IP address: 192.168.56.10
- K3s v1.34.13+k3s1
- Helm v3.19.0
- gtp5g and SCTP kernel modules
- IPv4 forwarding
- local-path StorageClass

VM2:

- IP address: 192.168.56.20
- Route toward the VM1 Kubernetes Pod subnet
- Reserved for UERANSIM and vehicle simulation

Development environment:

- WSL Ubuntu
- Git
- Helm v3.19.0
- Python 3
- PyYAML

## 3. Task 2.1 — Git preparation

Development was performed on the feature/5g-core
branch created from main.

For future reproduction, clone the repository and
use the commit containing the completed Phase 2 work.

    git clone git@github.com:baymik-moh01/auto5g-edge.git
    cd auto5g-edge

Repository access and SSH authentication are required.

## 4. Task 2.2 — Integration contracts

Review the project contracts before modifying
network parameters.

Baseline V1 configuration:

- MCC: 001
- MNC: 01
- TAC: 000001
- SST: 1
- SD: 000001
- DNN: auto5g-telemetry
- UE subnet: 10.61.0.0/16

Safety and telemetry traffic use the same slice
during the baseline experiment.

Future safety slice:

- SST: 2
- SD: 000002
- DNN: auto5g-safety
- UE subnet: 10.60.0.0/16

The safety slice is not enabled in V1.

## 5. Task 2.3 — Obtain the original Helm chart

For upstream comparison, create a separate workspace:

    mkdir -p ~/auto5g-lab
    cd ~/auto5g-lab

    git clone https://github.com/free5gc/free5gc-helm.git
    cd free5gc-helm

    git checkout --detach 0d0b4b392bbb1b099acb9a1b37c39e0647ff6d4c

    git rev-parse HEAD
    git describe --tags --exact-match

Expected tag: v4.2.2

The upstream chart is located in charts/free5gc.

Do not modify the original upstream repository.

## 6. Task 2.4 — Prepare the single-UPF chart

The customized chart is already included in the
Auto5G Edge repository at:

5g-core/helm/free5gc/

To understand how it was prepared:

1. Copy the original upstream chart.
2. Replace the SMF ConfigMap template with the
   upstream smf-configmap-single-upf.yaml template.
3. Replace SMF default values with single-upf-values.yaml.
4. Align the SMF image tag with v4.2.2.
5. Configure single-UPF architecture.
6. Disable Multus.
7. Enable the required network functions.
8. Disable N3IWF, NEF and DBPython.

The exact final configuration is maintained in:

gitops/environments/baseline/values.yaml

Use the committed values file rather than manually
reconstructing every YAML block.

## 7. Task 2.5 — AMF

Configure the private PLMN, tracking area, slice,
DNN and network name.

Expose N2 through an SCTP NodePort:

- Service port: 38412
- NodePort: 31412

See 5g-core/configs/amf.md.

## 8. Task 2.6 — SMF

Configure the single-UPF topology.

Align the supported slice, DNN and UE address pool.

Resolve the UPF address through its headless Service.

See 5g-core/configs/smf.md.

## 9. Task 2.7 — UPF

Configure dynamic Pod IP substitution, gtp5g,
PFCP, GTP-U forwarding and NAT.

The UPF headless Service exposes UDP port 8805.

The N3 interface uses UDP port 2152 on the Pod IP.

See 5g-core/configs/upf.md.

## 10. Task 2.8 — Remaining components

Align the NRF, AUSF and NSSF network parameters.

Retain the relevant upstream configurations for
UDM, UDR, PCF and CHF.

Configure MongoDB with:

- One StatefulSet replica.
- 6Gi persistent storage.
- local-path StorageClass.
- Dynamic volume provisioning.

Disable the original static MicroK8s PV using:

    mongodb:
      extraDeploy: []

Modify the WebUI Service template so that nodePort
is rendered only for compatible Service types.

Use ClusterIP for the baseline WebUI Service.

See 5g-core/configs/README.md for component documentation.

## 11. Task 2.9 — Validate the baseline

Execute from the Auto5G Edge repository root.

Strict Helm lint:

    helm lint ./5g-core/helm/free5gc \
      --strict \
      -f gitops/environments/baseline/values.yaml

Render the manifests:

    helm template free5gc ./5g-core/helm/free5gc \
      --namespace free5gc \
      --skip-tests \
      -f gitops/environments/baseline/values.yaml \
      > /tmp/auto5g-rendered-baseline.yaml

Run the reusable static validation script:

    python3 5g-core/validation/validate-baseline.py \
      /tmp/auto5g-rendered-baseline.yaml

Expected resource inventory:

- 13 ConfigMaps
- 11 Deployments
- 15 Services
- 14 Secrets
- 1 StatefulSet
- 1 NetworkPolicy
- 1 PodDisruptionBudget
- 1 ServiceAccount

Total: 57 resources.

No standalone Pods or static PersistentVolumes
should be rendered.

## 12. Kubernetes API validation

Run against the intended VM1 K3s cluster.

If the free5gc namespace does not exist, perform
preliminary validation using the default namespace:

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

Expected: all 57 resources accepted.

No resources are persisted by this operation.

Do not execute kubectl apply without --dry-run=server.

## 13. Task 2.10 — Documentation

The repository documents:

- Original upstream chart provenance.
- All local chart modifications.
- Individual network functions.
- Baseline network configuration.
- Validation results.
- Security limitations.
- Reproduction procedures.
- Remaining runtime tests.

## 14. Task 2.11 — Git integration

The customized chart, baseline values, documentation
and validation script are maintained in Git.

Before committing:

1. Review changed files.
2. Verify upstream demonstration file provenance.
3. Check project-owned files for whitespace errors.
4. Verify that no real credentials are staged.
5. Reconstruct the repository from the Git index.
6. Validate and render the staged chart.
7. Compare working and staged rendered manifests.

Changes are integrated through a pull request.

## 15. Phase 2 completion criteria

- Customized chart available in Git.
- Upstream version pinned.
- Single-UPF configuration complete.
- Baseline network parameters aligned.
- Strict Helm lint passed.
- Static configuration checks passed.
- Kubernetes API validation passed.
- Documentation complete.
- Reusable validation script available.
- Pull request merged into main.

## 16. Remaining work

Phase 2 does not demonstrate a running 5G network.

Future phases will implement:

- GitHub Actions continuous integration.
- Argo CD deployment.
- Network function runtime validation.
- UERANSIM integration.
- Subscriber provisioning.
- UE registration and PDU sessions.
- End-to-end user-plane connectivity.
- Network slicing and QoS experiments.

The existing validated baseline must be preserved
until the GitOps deployment phase.
