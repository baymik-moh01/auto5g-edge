# Auto5G Edge — Phase 4 Technical Report

## 1. Executive summary

Phase 4 transformed the previously validated free5GC
Helm configuration into an operational Kubernetes
deployment managed through GitOps.

The deployment includes the 5G control plane,
user plane, persistent subscriber database,
administration interface and GitOps infrastructure.

Two vehicle subscribers were provisioned to prepare
the subsequent UERANSIM integration.

The deployment achieved its core implementation
objectives, but recurring infrastructure instability
requires conditional acceptance.

## 2. Phase objectives

The objectives of Phase 4 were:

- Prepare the Kubernetes runtime environment.
- Install and configure Argo CD.
- Establish secure GitHub repository access.
- Deploy free5GC using GitOps.
- Validate the deployed network functions.
- Correct runtime configuration inconsistencies.
- Provision two vehicle subscribers.
- Prepare the integration contract.
- Document deployment results and limitations.

## 3. Starting point

Phase 4 builds on three previous phases.

| Phase | Contribution |
|---|---|
| Phase 1 | Virtual infrastructure and networking |
| Phase 2 | Helm configuration and baseline validation |
| Phase 3 | Automated CI configuration validation |
| Phase 4 | GitOps deployment and runtime preparation |

The baseline configuration had already been
validated before deploying it to Kubernetes.

## 4. Task 4.1 - Infrastructure preparation

The existing VM1 infrastructure was verified
before deploying additional workloads.

The environment includes:

- Ubuntu Server 24.04.3 LTS.
- Four virtual CPUs.
- 12 GiB of allocated RAM.
- K3s v1.34.13+k3s1.
- Flannel Kubernetes networking.
- local-path persistent storage.
- SCTP kernel support.
- gtp5g kernel module version 0.9.16.

The host-only network connects the two project VMs.

VM1 uses 192.168.56.10.
VM2 uses 192.168.56.20.

### Engineering decisions

K3s was selected as a lightweight Kubernetes
distribution suitable for a constrained laboratory.

The gtp5g module provides kernel-level support
required by the free5GC UPF.

SCTP support is necessary for the N2 interface
between the gNB and AMF.

The persistent routing and NAT configuration
prepares communication between UERANSIM and
the Kubernetes Pod network.

## 5. Task 4.2 - Argo CD installation

Argo CD v3.6.3 was installed using a pinned
standard non-HA installation manifest.

Seven Argo CD pods were successfully deployed.

### Engineering decisions

Argo CD was selected to implement GitOps.

GitOps separates the desired infrastructure
configuration stored in Git from the actual
runtime state in Kubernetes.

Argo CD compares these states and provides
synchronization and health information.

A standard non-HA deployment was selected
to reduce laboratory resource requirements.

## 6. Task 4.3 - Administrative access

The Argo CD server remained an internal
Kubernetes ClusterIP service.

Administrative access was established using
Kubernetes port-forwarding and an SSH tunnel.

The browser accessed Argo CD through:

https://127.0.0.1:8443

The initial administrative secret was removed
after administrative access was configured.

### Engineering decisions

Internal services and loopback-bound tunnels
reduce unnecessary exposure of management interfaces.

No public ingress or external administrative
NodePort was required.

The deployment retains laboratory security
limitations and is not production hardened.

## 7. Task 4.4 - Repository authentication

A dedicated Ed25519 SSH deploy key was
generated for Argo CD repository access.

The public key was registered in GitHub
with read-only permissions.

The private key was provided to Argo CD
through a Kubernetes repository Secret.

Repository connectivity was successfully verified.

### Engineering decisions

Read-only repository access follows the
principle of least privilege.

Argo CD needs to retrieve deployment configuration
but does not need permission to modify the repository.

Private credentials remain outside Git.

Encryption of Kubernetes Secrets at rest
was not independently verified.

## 8. Task 4.5 - GitOps Application

The declarative Argo CD Application was added at:

gitops/applications/free5gc-baseline.yaml

The Application references:

- The Auto5G Edge GitHub repository.
- The main branch.
- The free5GC Helm chart.
- The baseline environment values.
- The free5gc destination namespace.

The Application was validated using Kubernetes
server-side dry-run before creation.

PR 7 introduced the Application definition.

### Engineering decisions

Manual synchronization was selected to maintain
control over deployment changes during integration.

GitHub Actions validates configuration changes.

Argo CD manages the application deployment.

Together, these components establish separate
continuous integration and delivery responsibilities.

Automatic synchronization and production-grade
progressive delivery are outside the current scope.

## 9. Task 4.6 - free5GC deployment

The initial Argo CD synchronization deployed
57 managed Kubernetes resources.

The deployed free5GC namespace contains:

- Ten 5G network function pods.
- One WebUI pod.
- One MongoDB pod.

The complete Kubernetes environment contains
22 pods across three namespaces.

| Namespace | Pods |
|---|---:|
| kube-system | 3 |
| argocd | 7 |
| free5gc | 12 |
| Total | 22 |

MongoDB uses a StatefulSet and a 6 GiB PVC.

### Engineering decisions

Helm provides reusable deployment templates.

The baseline values define project-specific
network settings and resource allocations.

Persistent storage separates database data
from the lifecycle of individual containers.

The local-path provisioner is suitable for
the single-node laboratory but does not provide
multi-node storage resilience.

## 10. Task 4.7 - Functional core validation

### 10.1 MongoDB

MongoDB responded successfully to ping requests.

The persistent volume claim remained Bound.

The original volume identity was preserved
through the observed deployment and recovery events.

Database backup and restore capability
was not tested.

### 10.2 NRF

The NRF registration inventory was inspected
using stored network function profiles.

The final inventory contained nine unique
REGISTERED profiles.

The UPF is validated separately through PFCP
rather than requiring an NRF profile in this baseline.

### 10.3 AMF

The AMF exposes its N2 interface through
a Kubernetes SCTP NodePort.

External endpoint: 192.168.56.10:31412.

Internal target port: 38412.

The EndpointSlice and local SCTP listener
were successfully validated.

External gNB connectivity remains untested.

### 10.4 SMF and UPF

The SMF manages PDU sessions and controls
the UPF using the N4 PFCP interface.

The UPF forwards user-plane traffic and
connects UEs to the data network.

The initial PFCP association was successfully
established during deployment.

The SMF PFCP, UPF PFCP and UPF GTP-U sockets
were verified.

The UPF GTP interface, UE address pool route,
IP forwarding and NAT configuration were present.

Current PFCP communication after infrastructure
interruptions remains to be independently verified.

No actual UE traffic was generated.

### 10.5 NSSF configuration correction

Runtime inspection identified legacy example
selection entries in the NSSF configuration.

These entries did not match the intended
Telemetry-only baseline.

The Helm templates and baseline values were
updated to define the intended NSSF selection
configuration explicitly.

The automated validator was strengthened.

Results:

- Static configuration checks: 56/56.
- Manual negative regression tests: 5/5.
- Rendered resource inventory: unchanged at 57.
- Modified resources: NSSF ConfigMap and Deployment.
- NSSF rollout: successful.

PR 8 introduced the correction.

The corrected NSSF registered successfully
with the NRF.

Actual UE slice selection remains untested.

### 10.6 WebUI administration

The WebUI was retained as an internal service.

Kubernetes port-forward connections experienced
interruptions during infrastructure instability.

A direct SSH tunnel to the WebUI ClusterIP
provided a working alternative access path.

The Windows browser accessed the interface at:

http://127.0.0.1:5501/login

This workaround addresses administrative access
but does not resolve the infrastructure incident.

### 10.7 NRF duplicate registration correction

Duplicate AF and AUSF registrations were observed
after network function restarts.

Runtime identities and registration logs were
examined to distinguish current and obsolete profiles.

The registration inventory was backed up locally.

Two obsolete profiles were removed through
the NRF management API.

The inventory decreased from 11 to 9 profiles.

All nine intended profiles were preserved.

The final inventory contained no duplicate
AF or AUSF registrations.

## 11. Task 4.8 - Subscriber provisioning

Two simulated vehicle subscribers were created.

| Vehicle | SUPI |
|---|---|
| CAR01 | imsi-001010000000001 |
| CAR02 | imsi-001010000000002 |

Each subscriber uses independent
authentication credentials.

The authentication configuration uses
5G-AKA and OPc.

The database contained nine relevant
subscription and policy records per subscriber.

The private UERANSIM files were generated
from the integration templates.

Static configuration validation passed
35 out of 35 checks.

The files were retained outside Git and
transferred privately to Group 2.

Receipt confirmation remains pending.

Exact equality between database credentials
and private UE credentials has not been
independently verified.

Runtime authentication remains untested.

## 12. Baseline V1 network slice

The first deployment deliberately uses
only the Telemetry slice.

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| TAC | 000001 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| PDU session type | IPv4 |
| Address pool | 10.61.0.0/16 |
| Default 5QI | 9 |

### Engineering decisions

A single-slice baseline reduces integration
complexity and allows the fundamental
registration and connectivity procedures
to be validated first.

Baseline V2 will introduce the Safety slice.

Baseline V3 will introduce differentiated
QoS enforcement and evaluation.

Network slice configuration alone does not
demonstrate resource isolation or guaranteed
QoS performance.

## 13. Integration contract

PR 9 introduced the public integration contract.

File:

contracts/baseline-v1-integration.md

The contract defines the expected network
interfaces, slice configuration, subscriber
parameters and integration prerequisites.

Authentication credentials are not included.

The principal integration endpoints are:

| Interface | Endpoint |
|---|---|
| N2 | 192.168.56.10:31412/SCTP |
| N3 | 10.42.0.27:2152/UDP |
| N4 SMF | 10.42.0.23:8805/UDP |
| N4 UPF | 10.42.0.27:8805/UDP |

Pod IP addresses are dynamic.

The current endpoints must be verified
before activating UERANSIM.

## 14. Task 4.9 - Final validation

The final validation consolidated
configuration, deployment and runtime
observations collected on December 5, 2026.

| Validation | Result |
|---|---|
| Static baseline checks | 56/56 |
| NSSF negative regression tests | 5/5 |
| Kubernetes pods | 22/22 Ready at snapshot |
| free5GC deployments | 11/11 Available |
| Argo CD managed resources | 57/57 Synced |
| NRF profiles | 9 unique REGISTERED |
| MongoDB ping | Successful |
| Persistent storage | Bound |
| Provisioned subscribers | 2 |
| Subscription and policy records | 18 |
| Private UE static checks | 35/35 |
| Infrastructure acceptance criteria | 8/9 |

The final observed GitOps status was
Synced and Healthy.

These results do not establish continuous
availability or end-to-end 5G connectivity.

## 15. Resource consumption

The final resource snapshot was collected
without active UEs or vehicle traffic.

| Metric | Observed value |
|---|---|
| VM1 CPU allocation | 4 vCPUs |
| VM1 RAM allocation | 12 GiB |
| Node CPU usage | 808m |
| Node CPU utilization | 20 percent |
| Node memory usage | 2159 MiB |
| Available VM memory | 9.7 GiB |
| Available disk space | 81 GiB |

### Namespace consumption

| Namespace | CPU | Memory |
|---|---:|---:|
| kube-system | 10m | 81 MiB |
| argocd | 12m | 202 MiB |
| free5gc | 284m | 178 MiB |
| Total | 306m | 461 MiB |

The observed baseline resource consumption
is relatively low compared with the allocated
virtual machine capacity.

These measurements are not representative
of a loaded 5G network.

## 16. Infrastructure incident

During Phase 4, the virtualized infrastructure
experienced recurring kernel soft lockups,
RCU stalls and timing anomalies.

The container runtime and Kubernetes API
experienced intermittent responsiveness failures.

CPU pressure reached 31.94 percent despite
relatively low measured CPU utilization.

Memory and disk exhaustion were not observed.

The interaction between the Windows hypervisor
and VirtualBox NEM remains the leading
infrastructure hypothesis.

The definitive root cause has not been established.

The existing computer and VM configurations
were intentionally preserved.

The infrastructure incident remains unresolved.

Reliable QoS benchmarking is deferred.

## 17. Security considerations

Security measures implemented include:

- Dedicated read-only GitHub deploy key.
- Private credentials excluded from Git.
- Owner-only private UE configuration files.
- Independent subscriber authentication credentials.
- Internal administrative services.
- SSH-based administrative access.
- Automated baseline configuration validation.

Remaining laboratory limitations include:

- Default WebUI credentials.
- Unauthenticated internal MongoDB.
- Internal HTTP communication.
- Single-node Kubernetes architecture.
- Broad default Argo CD project permissions.
- Unverified Kubernetes Secret encryption at rest.
- No independently validated backup and restore.

The deployment is not intended for
public production exposure.

## 18. Git and configuration traceability

| Pull request | Contribution |
|---|---|
| PR 7 | Declarative Argo CD Application |
| PR 8 | NSSF configuration correction |
| PR 9 | Baseline V1 integration contract |

Historical compared revision:

c66423b0747b16af33531b735a7c80010ec4ff30

Historical last synchronization revision:

c5f989fc704fdf4b0d009705f6933b3ff27d3249

The difference is explained by the
documentation-only changes introduced by PR 9.

The final documentation changes are prepared
on a separate branch.

## 19. Architecture and evidence

Detailed architecture:

[Phase 4 deployment architecture](../architecture/phase-4-deployment.md).

Detailed technical results:

[Phase 4 validation results](../phase-4-validation-results.md).

Deployment procedure:

[Phase 4 reproduction guide](../phase-4-reproduction-guide.md).

Infrastructure incident:

[Infrastructure incident report](../integration/infrastructure-incident.md).

The reproduction guide documents the procedure
but has not been independently executed
end to end on a fresh cluster.

## 20. Screenshot evidence inventory

| ID | Evidence | Collection status |
|---|---|---|
| F4-01 | GitHub Actions CI validation | Organize existing evidence |
| F4-02 | Argo CD Synced and Healthy | Organize existing evidence |
| F4-03 | Argo CD resource topology | To confirm |
| F4-04 | Kubernetes node and pods | Terminal output collected |
| F4-05 | MongoDB persistent volume | Terminal output collected |
| F4-06 | NRF registration inventory | Terminal output collected |
| F4-07 | Initial PFCP association | Log output collected |
| F4-08 | WebUI subscriber inventory | Organize existing evidence |
| F4-09 | Private UE static validation | Terminal output collected |
| F4-10 | Integration contract PR | Organize existing evidence |
| F4-11 | Resource consumption | Terminal output collected |
| F4-12 | Infrastructure incident | Log output collected |

This inventory does not claim that every
screenshot has been saved to the repository.

Sensitive values must be excluded from
all shared screenshots.

## 21. Remaining integration requirements

The subsequent integration phase must verify:

- Group 2 handover acknowledgement.
- Database and UE credential equality.
- Kubernetes infrastructure responsiveness.
- Current SMF-UPF PFCP communication.
- Current AMF and UPF endpoints.
- VM2 routing and gNB configuration.
- gNB NG Setup.
- CAR01 and CAR02 authentication.
- UE registration.
- IPv4 PDU session establishment.
- End-to-end user-plane connectivity.
- Vehicle and Edge application integration.

Safety slice deployment and differentiated
QoS enforcement will follow the baseline
runtime integration.

## 22. Final assessment

Phase 4 established the GitOps-managed
free5GC Baseline V1 deployment.

The core deployment, configuration corrections,
subscriber provisioning and integration
contract achieved their intended objectives.

Recurring infrastructure instability prevents
unconditional deployment acceptance.

Phase 4 is conditionally accepted as the
foundation for further functional integration.

The project does not yet claim successful
end-to-end 5G connectivity, production readiness,
continuous availability or validated QoS performance.
