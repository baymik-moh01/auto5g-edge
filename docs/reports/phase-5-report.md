# Auto5G Edge — Phase 5 Final Report

## 1. Executive Summary

Phase 5 focused on integrating the deployed
free5GC Core with the UERANSIM Radio Access
Network and two simulated vehicle UEs.

The objective was to establish a functional
5G Standalone communication baseline before
introducing Edge application communication,
advanced network slicing and differentiated QoS.

The final validation session on December 15,
2026 demonstrated concurrent user-plane
connectivity for both vehicle UEs.

The reported concurrent test achieved
120 successful ICMP responses out of
120 transmitted requests, with 0% packet loss.

Phase 5 receives conditional functional
acceptance for Baseline V1.

Remaining infrastructure and policy limitations
are explicitly excluded from this acceptance.

## 2. Phase Objectives

The main objectives were:

- Integrate UERANSIM with the deployed Core.
- Establish gNB communication with the AMF.
- Validate two independent vehicle subscribers.
- Establish IPv4 PDU sessions.
- Configure UE transport and source routing.
- Demonstrate concurrent user-plane connectivity.
- Identify and recover integration incidents.
- Establish the foundation for Edge integration.

Multi-slice isolation and differentiated QoS
were outside the functional acceptance scope.

## 3. Starting Point

Phase 5 builds upon the free5GC Baseline V1
deployment established during Phase 4.

The previous phase provided:

- A single-node K3s infrastructure.
- An Argo CD managed free5GC deployment.
- Validated Helm baseline configuration.
- Core network functions and MongoDB.
- AMF N2 exposure through Kubernetes NodePort.
- Two provisioned vehicle subscribers.
- Private UE authentication configurations.
- A baseline integration contract.

Phase 5 extended this deployment with
runtime RAN and UE integration.

## 4. Technical Environment

| Component | Technology |
|---|---|
| Virtualization | VirtualBox |
| Operating system | Ubuntu Server 24.04 LTS |
| Container orchestration | K3s v1.34.13+k3s1 |
| 5G Core | free5GC v4.2.2 |
| RAN and UE simulation | UERANSIM v3.3.0 |
| GTP-U kernel module | gtp5g v0.9.16 |
| Core kernel | 6.8.0-155-generic |
| Kubernetes networking | Flannel |
| GitOps | Argo CD |
| Continuous integration | GitHub Actions |
| Development | WSL2 Ubuntu |

The infrastructure consists of two
interconnected virtual machines.

## 5. Implemented Architecture

VM1 hosts the Kubernetes-based 5G Core.

VM2 hosts the simulated gNB and both
vehicle UEs.

| Component | Address |
|---|---|
| Core VM | 192.168.56.10 |
| RAN VM | 192.168.56.20 |
| AMF N2 endpoint | 192.168.56.10:31412 |
| gNB N3 address | 192.168.56.20 |
| Telemetry UE pool | 10.61.0.0/16 |

The primary communication interfaces are:

| Interface | Role |
|---|---|
| Simulated radio | UE-to-gNB communication |
| N2 | gNB-to-AMF control plane |
| N3 | gNB-to-UPF user plane |
| N4 | SMF-to-UPF session control |
| N6 | UPF-to-Data Network communication |

N2 communication uses SCTP through
the AMF Kubernetes NodePort.

N3 communication uses GTP-U through
direct routing towards the UPF Pod network.

Detailed architecture:

[Phase 5 architecture](../architecture/phase-5-ran-integration.md).

## 6. Work Completed

### 6.1 Infrastructure Recovery

The Core infrastructure was inspected
and recovered following operational incidents.

The gtp5g module was rebuilt for the
updated Linux kernel.

The final functional validation proceeded
after restoring the required networking
and Core availability.

Long-term infrastructure stability
remains a known limitation.

### 6.2 Core Network Verification

The integration work included verification
of the relevant network functions.

The SMF-UPF communication issue was recovered.

Stale NRF registrations were identified
and cleaned up during the recovery process.

The final reported NRF inventory contained
nine registered network function profiles.

### 6.3 RAN Integration

The simulated gNB was integrated
with the AMF through the N2 interface.

The gNB used the VM2 transport address
and the AMF NodePort exposed on VM1.

Successful NG Setup established the
RAN control-plane integration.

### 6.4 Vehicle UE Integration

Two independent subscribers were used:

- CAR-01.
- CAR-02.

Both vehicles established registration
and IPv4 PDU sessions.

CAR-02 required recovery following
a T3580 timer expiry.

Both vehicles participated in the final
concurrent user-plane validation.

### 6.5 Transport and UE Networking

The integration relied on:

- VM1 IPv4 forwarding.
- Pod-to-RAN NAT exemption.
- VM2 route towards the Core Pod subnet.
- Independent UE TUN interfaces.
- Source-based policy routing.

The observed runtime UE mapping was:

| Vehicle | IPv4 address | TUN |
|---|---|---|
| CAR-01 | 10.61.0.1 | uesimtun0 |
| CAR-02 | 10.61.0.2 | uesimtun1 |

These values are runtime observations
and may change in future deployments.

### 6.6 User-Plane Validation

Individual and concurrent connectivity
tests were performed through the UE tunnels.

The reported final validation included
successful ICMP communication,
N3 GTP-U observations and UPF
interface counter increments.

## 7. Baseline Slice Configuration

Phase 5 validated the Telemetry slice.

| Parameter | Value |
|---|---|
| PLMN | 00101 |
| TAC | 1 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| Session type | IPv4 |
| UE pool | 10.61.0.0/16 |
| Configured default 5QI | 9 |

Both vehicles used the same slice
and shared one gNB and one UPF.

Independent vehicle sessions do not
constitute multi-slice isolation.

The Safety slice is reserved for
subsequent integration and validation.

## 8. Technical Results

| Validation criterion | Result |
|---|---|
| gNB NG Setup | PASS |
| CAR-01 registration | PASS |
| CAR-02 registration | PASS |
| CAR-01 PDU session | PASS |
| CAR-02 PDU session | RECOVERED |
| Distinct UE IPv4 addresses | PASS |
| Independent source routing | PASS |
| Individual UE connectivity | PASS |
| Concurrent UE connectivity | PASS |
| N3 user-plane traffic | PASS |
| UPF counter stability | CONDITIONAL PASS |

Reported final concurrent test:

| Metric | Result |
|---|---:|
| Active vehicle UEs | 2 |
| Transmitted ICMP requests | 120 |
| Successful ICMP responses | 120 |
| Lost packets | 0 |
| Packet loss | 0% |
| Success rate | 100% |

The historical UPF TX error counter
remained unchanged at 10 during
the final validation interval.

No additional TX errors were reported
during that interval.

Raw runtime logs and packet captures
were not identified among tracked
repository files during documentation.

The detailed results and evidence
limitations are documented in:

[Phase 5 validation results](../phase-5-validation-results.md).

## 9. Incidents and Recovery

| Incident | Final status |
|---|---|
| Kernel soft lockup | Residual risk |
| Missing gtp5g module | Resolved for current kernel |
| UPF service resolution | Recovered |
| Stale NRF registrations | Recovered |
| DNAI/PCC errors | Open |
| CAR-02 T3580 expiry | Recovered |
| Historical UPF TX errors | Monitoring |
| Historical user-plane failure | Connectivity restored |

The recovery actions established
functional baseline connectivity.

However, successful recovery does not
guarantee recurrence-free operation.

Detailed incident documentation:

[Phase 5 recovery and incidents](../integration/phase-5-recovery-and-incidents.md).

## 10. Deliverables

Phase 5 provides the following
documentation deliverables:

| Deliverable | Purpose |
|---|---|
| Architecture document | Technical topology and communication flow |
| Recovery and incident report | Operational problems and recovery knowledge |
| Reproduction guide | Integration and validation procedures |
| Validation results | Technical observations and acceptance matrix |
| Final report | Consolidated phase summary |

Documents:

- [Architecture](../architecture/phase-5-ran-integration.md).
- [Recovery and incidents](../integration/phase-5-recovery-and-incidents.md).
- [Reproduction guide](../phase-5-reproduction-guide.md).
- [Validation results](../phase-5-validation-results.md).
- [Final report](phase-5-report.md).

The reproduction guide documents
known procedures and explicitly identifies
runtime configuration details that
require additional evidence.

Full reconstruction on a fresh environment
has not yet been independently validated.

## 11. Remaining Limitations

The following capabilities remain
unvalidated or incomplete:

- Long-term infrastructure stability.
- Complete restart resilience.
- Automatic recovery after Pod IP changes.
- DNAI and PCC rule enforcement.
- Safety slice connectivity.
- Multi-slice traffic isolation.
- Differentiated QoS enforcement.
- Reliable latency and bandwidth benchmarks.
- Application-level Edge communication.
- Large-scale vehicle simulation.

The radio environment is simulated.

The deployment is not highly available.

Raw historical evidence preservation
also requires improvement.

These limitations must remain visible
during subsequent project demonstrations.

## 12. Acceptance Decision

Phase 5 acceptance status:

    CONDITIONAL FUNCTIONAL PASS

Accepted scope:

    BASELINE V1
    SINGLE TELEMETRY SLICE
    TWO SIMULTANEOUS VEHICLE UEs

The accepted result demonstrates
functional 5G user-plane connectivity
within the observed laboratory environment.

The acceptance does not imply:

- Production readiness.
- Guaranteed network availability.
- Successful policy enforcement.
- Validated multi-slice isolation.
- Guaranteed latency or bandwidth.
- Completed application integration.

The accepted baseline should be preserved
before introducing additional changes.

## 13. Transition to Phase 6

Phase 6 will focus on:

    Edge Computing and Vehicle Application Integration

The next objectives are:

1. Review the existing Edge implementation.
2. Review the vehicle application contract.
3. Establish an accessible Edge service endpoint.
4. Associate vehicle traffic with the intended
   UE source address or TUN interface.
5. Transmit application telemetry through
   the 5G user plane.
6. Validate Edge request processing.
7. Validate application response delivery.
8. Demonstrate simultaneous application
   communication for both vehicles.
9. Collect application and network evidence.

The exact implementation must be aligned
with the existing team branches and contracts.

HTTP requests through the VM management
network alone are insufficient to establish
successful 5G application integration.

The functional Telemetry baseline must
remain operational throughout this phase.

Safety slicing and differentiated QoS
will be introduced in subsequent work.

## 14. Conclusion

Phase 5 established the functional
network foundation of Auto5G Edge.

The integration connected the deployed
free5GC Core with UERANSIM and two
independent simulated vehicle UEs.

Both vehicles successfully communicated
during the reported concurrent test,
achieving 120 out of 120 ICMP responses
with zero packet loss.

Despite remaining infrastructure and
policy limitations, the demonstrated
Baseline V1 is sufficient to proceed
with controlled Edge application integration.

Phase 5 is conditionally accepted
within the documented functional scope.
