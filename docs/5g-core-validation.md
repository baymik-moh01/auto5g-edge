# Phase 2 — 5G Core Validation Report

Date: 1 December 2026

## Objective

Prepare and validate the customized free5GC Helm chart
before its deployment through the GitOps pipeline.

## Validation environment

- Ubuntu Server VM1
- K3s v1.34.13+k3s1
- Helm 3.19.0
- PyYAML 6.0.1
- Node name: 5g-core
- Allocatable CPU: 4
- Allocatable memory: 12248288Ki

## Automated configuration validation

| Component | Checks passed |
|---|---:|
| AMF | 7/7 |
| SMF | 12/12 |
| UPF and PFCP Service | 15/15 |
| NRF | 1/1 |
| AUSF | 2/2 |
| NSSF | 8/8 |
| WebUI | 3/3 |
| Cross-component consistency | 8/8 |
| Final storage and resource inventory | 6/6 |
| Total | 62/62 |

These are cumulative static configuration checks
executed during Phase 2, not runtime tests.

## Helm validation

Strict Helm lint: PASS

Manifest rendering: PASS

## Kubernetes API validation

Server-side dry run: PASS

All 57 final resources were accepted by the
Kubernetes API server using a temporary rendering
in the existing default namespace.

No resources were persisted.

## Final manifest inventory

| Resource | Count |
|---|---:|
| ConfigMap | 13 |
| Deployment | 11 |
| NetworkPolicy | 1 |
| PodDisruptionBudget | 1 |
| Secret | 14 |
| Service | 15 |
| ServiceAccount | 1 |
| StatefulSet | 1 |
| Total | 57 |

## Configuration improvements

- Single-UPF architecture selected.
- Multus disabled.
- PLMN, slice and DNN parameters aligned.
- Dynamic UPF Pod IP configuration preserved.
- MongoDB persistent storage configured.
- Unnecessary MicroK8s PersistentVolume disabled.
- WebUI NodePort exposure removed.
- Upstream Helm test Pods excluded.
- Upstream certificate provenance checked.
- Kubelet sysctl authorization verified.

## Infrastructure validation

- K3s node Ready.
- Required kernel modules loaded.
- IPv4 forwarding enabled.
- UPF sysctl permitted by effective kubelet configuration.
- local-path StorageClass available.
- Baseline regular container requests fit within
  total node allocatable resources.

## Cluster state after validation

- CoreDNS: Running
- Local-path provisioner: Running
- Metrics Server: Running
- No Helm releases installed
- No free5GC Pods
- No PersistentVolumes
- No PersistentVolumeClaims
- No free5gc namespace

## Remaining runtime validation

The following tests must be performed after deployment:

- Container image availability and successful pulls.
- Pod startup, scheduling and readiness.
- MongoDB volume provisioning and persistence.
- Network function registration with NRF.
- Internal Service discovery and database connectivity.
- NSSF runtime acceptance and slice availability.
- PFCP association between SMF and UPF.
- Recovery after UPF Pod recreation.
- NGAP connectivity between gNB and AMF.
- Subscriber provisioning and authentication.
- UE registration and PDU session establishment.
- UE IP allocation.
- Bidirectional GTP-U traffic.
- End-to-end application connectivity.

## Conclusion

The baseline chart has passed static configuration
and preliminary Kubernetes API validation.

It is ready for Git integration and CI preparation.

Runtime operation is not yet validated.

## Reusable automated validator

Script: 5g-core/validation/validate-baseline.py

| Category | Passed |
|---|---:|
| Resource inventory | 5/5 |
| MongoDB | 4/4 |
| Kubernetes Services | 8/8 |
| Network configuration | 14/14 |
| Container images | 1/1 |
| Certificate fixtures | 16/16 |
| Total | 48/48 |

Failed checks: 0

Result: BASELINE VALIDATION PASSED

The reusable validator consolidates selected checks
from the original Phase 2 validation process.

These 48 checks are separate from the original
62 cumulative configuration checks.

The validator will be reused during Phase 3
continuous integration.
