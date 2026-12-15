# Auto5G Edge — Phase 5 Validation Results

## 1. Objective

Validate the runtime integration between the
Kubernetes-based free5GC Core and UERANSIM.

The primary objective is to demonstrate
functional end-to-end 5G user-plane connectivity
for two independent vehicle UEs using
the Telemetry slice.

Validation date: December 15, 2026.

Acceptance scope: Baseline V1.

## 2. Validation Environment

| Component | Configuration |
|---|---|
| Core VM | 192.168.56.10 |
| RAN VM | 192.168.56.20 |
| Operating system | Ubuntu Server 24.04 LTS |
| Kubernetes | K3s v1.34.13+k3s1 |
| free5GC | v4.2.2 |
| UERANSIM | v3.3.0 |
| gtp5g | v0.9.16 |
| Core kernel | 6.8.0-155-generic |
| CNI | Flannel |
| Deployment management | Argo CD |
| Radio environment | Simulated |
| Number of vehicle UEs | 2 |

The test environment is a single-node
Kubernetes laboratory deployment.

It is not intended to represent
a production-grade 5G infrastructure.

## 3. Validation Methodology

The validation was performed progressively:

1. Verify infrastructure readiness.
2. Verify free5GC network functions.
3. Inspect SMF-UPF communication.
4. Verify transport networking.
5. Establish gNB NG Setup.
6. Register CAR-01.
7. Establish the CAR-01 PDU session.
8. Register CAR-02.
9. Establish the CAR-02 PDU session.
10. Inspect UE addressing and policy routing.
11. Validate individual UE connectivity.
12. Validate concurrent UE connectivity.
13. Inspect N3 traffic and UPF counters.
14. Record incidents and remaining limitations.

Successful infrastructure checks alone
are insufficient to validate the user plane.

Functional acceptance requires successful
runtime communication through the UE tunnels.

## 4. Evidence Classification

The following status definitions are used:

| Status | Meaning |
|---|---|
| PASS | Functional result reported as successful |
| CONDITIONAL PASS | Functional result with remaining limitations |
| RECOVERED | Initial failure followed by successful recovery |
| OPEN | Unresolved technical issue |
| NOT TESTED | Validation not performed or not established |
| DEFERRED | Validation assigned to a subsequent phase |

This document consolidates historical
validation observations.

Raw terminal logs and packet captures were
not identified among tracked repository files
during documentation preparation.

Exact timestamps, packet-level details and
unavailable numerical measurements are
therefore not reconstructed.

The reported results must be correlated
with original runtime evidence when available.

## 5. Infrastructure Validation

| Validation criterion | Result |
|---|---|
| Kubernetes runtime availability | PASS |
| free5GC runtime availability | PASS |
| SCTP support | PASS |
| gtp5g module availability | PASS after recovery |
| IPv4 forwarding | PASS |
| Pod-to-RAN NAT exemption | PASS |
| VM2 transport routing | PASS |
| Long-term infrastructure stability | OPEN |
| Full restart resilience | NOT TESTED |

The gtp5g module required reconstruction
following a kernel update.

Kernel soft lockups remain a residual
infrastructure risk.

Successful functional integration does not
establish long-term infrastructure stability.

## 6. Runtime Network Addressing

The following addresses were reported
during the final validation session.

| Component | Observed address |
|---|---|
| VM1 | 192.168.56.10 |
| VM2 | 192.168.56.20 |
| AMF N2 endpoint | 192.168.56.10:31412 |
| AMF Pod | 10.42.0.95 |
| SMF Pod | 10.42.0.101 |
| UPF Pod | 10.42.0.97 |
| NRF Service | 10.43.80.68:8000 |
| CAR-01 | 10.61.0.1 |
| CAR-02 | 10.61.0.2 |

Kubernetes Pod addresses and UE addresses
are dynamic runtime observations.

They must not be treated as permanent
configuration values.

## 7. Control Plane Validation

### 7.1 NRF Registration

Stale network function registrations
were identified during recovery.

The reported final clean inventory
contained nine registered NF profiles.

| Network function | Expected count |
|---|---:|
| AF | 1 |
| AMF | 1 |
| AUSF | 1 |
| CHF | 1 |
| NSSF | 1 |
| PCF | 1 |
| SMF | 1 |
| UDM | 1 |
| UDR | 1 |
| Total | 9 |

Result: RECOVERED.

Long-term registration consistency
after arbitrary restarts remains unverified.

### 7.2 AMF and N2

| Parameter | Value |
|---|---|
| gNB address | 192.168.56.20 |
| AMF NodePort | 31412/SCTP |
| AMF target port | 38412/SCTP |
| Protocol | NGAP over SCTP |

The gNB successfully communicated
with the AMF through the N2 interface.

Result: PASS.

### 7.3 SMF and UPF

| Parameter | Value |
|---|---|
| Interface | N4 |
| Protocol | PFCP |
| Transport | UDP |
| Port | 8805 |
| Observed UPF address | 10.42.0.97 |

A previous SMF-UPF service resolution
issue required recovery.

PFCP communication was subsequently
reported as operational.

Result: RECOVERED.

Continuous PFCP resilience across
arbitrary restarts is not established.

## 8. RAN Integration Validation

UERANSIM was used to simulate
the gNB and both vehicle UEs.

| Validation criterion | Result |
|---|---|
| gNB startup | PASS |
| SCTP connection to AMF | PASS |
| NG Setup | PASS |
| Simulated radio connectivity | PASS |
| CAR-01 integration | PASS |
| CAR-02 integration | PASS |

Both vehicles operated through the
same simulated gNB.

Physical radio coverage, mobility and
handover performance were not validated.

## 9. Subscriber Authentication and Registration

Two independently provisioned subscribers
were used during Phase 5.

| Vehicle | SUPI |
|---|---|
| CAR-01 | imsi-001010000000001 |
| CAR-02 | imsi-001010000000002 |

Authentication parameters:

| Parameter | Value |
|---|---|
| Authentication method | 5G-AKA |
| Operator code type | OPC |
| PLMN | 00101 |
| Authentication AMF | 8000 |

| Validation criterion | CAR-01 | CAR-02 |
|---|---|---|
| Runtime authentication | PASS | PASS |
| UE registration | PASS | PASS |
| Independent subscriber context | PASS | PASS |

Successful runtime authentication supports
the functional compatibility of the
subscriber and UE configurations.

The separate database credential equality
check is not claimed as independently executed.

Authentication keys and OPc values
are intentionally excluded from this report.

## 10. PDU Session Validation

Both UEs used the Telemetry slice.

| Parameter | Value |
|---|---|
| Slice | Telemetry |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| PDU session type | IPv4 |
| UE address pool | 10.61.0.0/16 |
| Configured default 5QI | 9 |

| Vehicle | PDU session | Observed IPv4 |
|---|---|---|
| CAR-01 | Established | 10.61.0.1 |
| CAR-02 | Established after recovery | 10.61.0.2 |

CAR-02 experienced a T3580 expiry
during session establishment.

The vehicle subsequently recovered
and participated in the final test.

Both vehicles maintained functional
PDU sessions during the accepted test.

The configured 5QI value does not prove
successful QoS enforcement.

Result: CONDITIONAL PASS.

## 11. UE Networking and Policy Routing

The observed UE interface mapping was:

| Vehicle | IPv4 address | Interface | Routing table |
|---|---|---|---|
| CAR-01 | 10.61.0.1 | uesimtun0 | rt_uesimtun0 |
| CAR-02 | 10.61.0.2 | uesimtun1 | rt_uesimtun1 |

The runtime configuration used independent
source-based policy routing.

The VM2 transport route was:

    10.42.0.0/24 via 192.168.56.10

VM1 forwarding and NAT exemptions
preserved the required transport addressing.

| Validation criterion | Result |
|---|---|
| Two distinct UE addresses | PASS |
| Two UE TUN interfaces | PASS |
| Independent source routing | PASS |
| Concurrent UE connectivity | PASS |
| Persistent routing after reboot | NOT TESTED |

Exact historical routing table identifiers
and rule priorities require additional evidence.

Result: PASS for the observed runtime state.

## 12. Individual User-Plane Validation

Each vehicle demonstrated successful
ICMP communication through its UE tunnel.

| Vehicle | UE interface | Connectivity |
|---|---|---|
| CAR-01 | uesimtun0 | PASS |
| CAR-02 | uesimtun1 | PASS |

Successful individual communication
established the initial functional baseline.

The exact individual packet counts,
ICMP destination and RTT measurements
are not available in the retained summary.

No numerical values are inferred.

## 13. Concurrent User-Plane Validation

The final validation tested both vehicle
UEs concurrently.

| Metric | Observed result |
|---|---|
| Simultaneously active UEs | 2 |
| Total transmitted ICMP requests | 120 |
| Total successful ICMP responses | 120 |
| Total lost packets | 0 |
| Aggregate packet loss | 0% |
| Aggregate success rate | 100% |

Calculation:

    Packet loss = (120 - 120) / 120 * 100
                = 0%

Both UEs successfully communicated
during the concurrent test.

Result: PASS.

This result establishes functional
concurrent user-plane connectivity.

It does not establish guaranteed latency,
bandwidth, QoS differentiation or scalability.

The exact test duration and per-vehicle
RTT statistics are not reconstructed.

## 14. N3 and GTP-U Validation

The N3 interface connects the simulated
gNB to the UPF.

| Parameter | Value |
|---|---|
| gNB transport address | 192.168.56.20 |
| Observed UPF address | 10.42.0.97 |
| Protocol | GTP-U |
| Transport | UDP |
| Port | 2152 |

The historical validation reported:

- GTP-U traffic on the N3 interface.
- Bidirectional user-plane communication.
- UPF interface counter increments.
- Successful ICMP responses through UE tunnels.

Result: PASS.

Raw packet captures were not identified
among tracked repository evidence.

Exact packet counts and tunnel identifiers
are therefore not reproduced here.

## 15. UPF Interface Counter Validation

The UPF presented a historical
TX error counter of 10.

| Metric | Reported value |
|---|---:|
| TX errors before final test | 10 |
| TX errors after final test | 10 |
| Additional observed TX errors | 0 |

The counter did not increase during
the recorded final validation interval.

User-plane traffic was successfully
forwarded during this interval.

Result: CONDITIONAL PASS.

The historical error counter remains
a monitoring consideration.

A stable counter during a limited test
does not prove permanent error-free operation.

Exact RX and TX packet totals
are not available in the retained summary.

## 16. Slice and Policy Validation

| Capability | Status |
|---|---|
| Telemetry slice connectivity | PASS |
| Telemetry PDU sessions | PASS |
| Two simultaneous Telemetry UEs | PASS |
| Safety slice connectivity | DEFERRED |
| Multi-slice isolation | NOT TESTED |
| PCC rule enforcement | OPEN |
| DNAI configuration | OPEN |
| Differentiated QoS | DEFERRED |
| Guaranteed bandwidth | NOT TESTED |

Both vehicles used the same
Telemetry slice during Phase 5.

The SMF continued to report errors
related to DNAI and PCC rule application.

These errors did not prevent the observed
baseline ICMP connectivity.

They remain relevant to subsequent
policy and QoS implementation.

Do not interpret successful UE connectivity
as successful multi-slice validation.

## 17. Incident and Recovery Summary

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

Detailed observations and recovery
precautions are documented in:

[Phase 5 recovery and incidents](integration/phase-5-recovery-and-incidents.md).

The remaining issues constrain the
scope of functional acceptance.

## 18. Consolidated Acceptance Matrix

| Validation domain | Result |
|---|---|
| Core runtime availability | PASS |
| RAN integration | PASS |
| N2 communication | PASS |
| N4 communication | RECOVERED |
| Subscriber authentication | PASS |
| UE registration | PASS |
| CAR-01 PDU session | PASS |
| CAR-02 PDU session | RECOVERED |
| UE addressing | PASS |
| Source-based policy routing | PASS |
| Individual connectivity | PASS |
| Concurrent connectivity | PASS |
| N3 user-plane traffic | PASS |
| UPF counter stability | CONDITIONAL PASS |
| Infrastructure stability | OPEN |
| PCC enforcement | OPEN |
| Full restart resilience | NOT TESTED |
| Multi-slice isolation | NOT TESTED |
| Application integration | DEFERRED |
| QoS benchmarking | DEFERRED |

Overall acceptance:

    CONDITIONAL FUNCTIONAL PASS
    BASELINE V1

The acceptance applies only to the
observed single-slice runtime configuration.

It does not establish production readiness.

## 19. Validation Limitations

The following limitations remain:

- No physical radio network.
- No high-availability deployment.
- No validated handover procedure.
- No long-duration stability test.
- No complete restart resilience test.
- No confirmed multi-slice isolation.
- No differentiated QoS enforcement.
- No reliable throughput benchmark.
- No retained numerical RTT statistics.
- No validated application-level traffic.
- Incomplete preservation of raw evidence.

The absence of these results must not
be interpreted as successful validation.

Future tests must collect timestamped
runtime evidence and explicit measurements.

## 20. Phase 6 Entry Criteria

The functional Phase 5 baseline provides
the necessary network foundation for
Edge application integration.

Before Phase 6 runtime testing:

1. Verify Core and RAN availability.
2. Verify the current UPF address.
3. Verify both vehicle PDU sessions.
4. Confirm the actual UE interface mapping.
5. Verify routing towards the Edge endpoint.
6. Review the application integration contract.
7. Preserve subscriber and baseline configurations.
8. Repeat baseline connectivity checks if needed.

Phase 6 must demonstrate application-level
communication through the intended UE tunnels.

Successful HTTP communication through
the management network alone will not
satisfy Phase 6 acceptance.

## 21. Conclusion

Phase 5 established a functional
5G Standalone integration baseline
for two independent simulated vehicle UEs.

Both vehicles successfully communicated
through the Telemetry slice during
the final concurrent validation.

The reported concurrent test achieved
120 successful ICMP responses from
120 transmitted requests.

Baseline V1 receives conditional
functional acceptance.

Advanced policy enforcement, network slicing,
restart resilience, application integration
and reliable QoS benchmarking remain
outside the current acceptance scope.

References:

- [Phase 5 architecture](architecture/phase-5-ran-integration.md).
- [Phase 5 reproduction guide](phase-5-reproduction-guide.md).
- [Phase 5 recovery and incidents](integration/phase-5-recovery-and-incidents.md).
- [Phase 5 report](reports/phase-5-report.md).
