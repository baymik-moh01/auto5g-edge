# Phase 5 — Recovery and Incident Report

## 1. Purpose

This document records the technical incidents,
recovery actions and remaining limitations
identified during Phase 5 of Auto5G Edge.

The objective is to preserve operational knowledge
and establish a transparent functional baseline
before Phase 6 application integration.

Validation date: December 15, 2026.

## 2. Incident Summary

| ID | Incident | Status |
|---|---|---|
| INC-01 | Kernel soft lockup | Residual risk |
| INC-02 | Missing gtp5g kernel module | Resolved |
| INC-03 | UPF service name resolution | Recovered |
| INC-04 | Stale NRF profiles | Resolved |
| INC-05 | DNAI/PCC rule application | Open |
| INC-06 | CAR-02 T3580 expiry | Recovered |
| INC-07 | Historical UPF TX errors | Monitoring |
| INC-08 | Historical user-plane failure | Connectivity restored |

## 3. INC-01 — Kernel Soft Lockup

### Observation

Kernel soft lockups were observed during
infrastructure operation.

Similar infrastructure instability had already
been documented during Phase 4.

### Impact

Kernel instability represents a potential risk
to Kubernetes availability, network processing
and 5G session continuity.

### Status

The final functional validation was successful.

However, the underlying cause of the kernel
instability has not been conclusively established.

Long-term infrastructure stability remains
outside the scope of Phase 5 acceptance.

## 4. INC-02 — Missing gtp5g Kernel Module

### Observation

Following a kernel update, the required gtp5g
module was unavailable for the running kernel.

### Impact

The free5GC UPF depends on gtp5g for
kernel-level GTP-U packet processing.

Without the required module, normal user-plane
operation cannot be guaranteed.

### Recovery

The gtp5g module version 0.9.16 was rebuilt
and installed for kernel 6.8.0-155.

### Status

Resolved for the validated kernel version.

Future kernel upgrades require verification
of module availability and compatibility.

## 5. INC-03 — UPF Service Name Resolution

### Observation

The SMF experienced a resolution issue involving
the UPF_SERVICE_NAME configuration.

This affected communication with the UPF
during PFCP association establishment.

### Recovery

A targeted SMF restart was performed.

PFCP communication with the observed UPF
address 10.42.0.97 was subsequently established.

### Status

Recovered during the validation session.

Permanent recovery across arbitrary pod
restarts has not yet been demonstrated.

## 6. INC-04 — Stale NRF Profiles

### Observation

Stale network function profiles remained
registered in the NRF.

These profiles could interfere with reliable
network function discovery.

### Recovery

Nine stale NRF profiles were removed.

Nine profiles remained after cleanup.

Both vehicle subscriber records were preserved.

### Status

Resolved for the observed runtime state.

Automatic cleanup and long-term profile
consistency require further evaluation.

## 7. INC-05 — DNAI and PCC Rule Application

### Observation

The SMF continued to report errors associated
with DNAI and PCC rule application.

Observed error indicators included:

- DNAI[]
- Invalid data path
- PccRuleId-1

These errors affected both vehicle sessions.

### Impact

The errors indicate that the intended policy
and data-path configuration is not fully validated.

However, they did not prevent successful
baseline ICMP connectivity for both UEs
during the final validation.

### Status

Open.

Functional user-plane connectivity must not
be interpreted as successful PCC enforcement,
QoS enforcement or network slicing isolation.

Further investigation is required before
advanced policy validation.

## 8. INC-06 — CAR-02 T3580 Expiry

### Observation

CAR-02 experienced a T3580 timer expiry
during PDU session establishment.

### Impact

The incident interrupted the normal
PDU session establishment procedure.

### Recovery

CAR-02 subsequently recovered and established
a functional PDU session.

Both vehicles participated in the final
concurrent connectivity test.

### Status

Recovered.

The definitive cause of the timer expiry
and its recurrence conditions remain
to be established.

## 9. INC-07 — Historical UPF TX Errors

### Observation

The UPF interface exposed a historical
TX error counter of 10.

### Validation

The observed counter remained at 10
during the final validation.

No additional TX errors were observed
in the recorded final test interval.

### Status

Monitoring.

The counter is retained as historical
diagnostic evidence.

A stable counter during a limited test
does not prove permanent error-free operation.

## 10. INC-08 — Historical User-Plane Failure

### Observation

A user-plane connectivity failure had
previously been encountered on December 9, 2026.

### Validated Network State

The final Phase 5 topology included:

- N2 connectivity through AMF NodePort 31412.
- Direct N3 routing to the UPF pod network.
- VM2 route toward 10.42.0.0/24 via VM1.
- VM1 IP forwarding and NAT exemptions.
- Independent UE TUN interfaces.
- Source-based policy routing for both UEs.

### Validation

The final concurrent ICMP test demonstrated
successful user-plane connectivity for both
vehicles.

The historical failure is therefore no longer
blocking the validated functional baseline.

### Status

Connectivity restored.

The individual contribution of every recovery
action to the historical failure has not been
conclusively isolated.

## 11. Final Recovery Validation

| Validation criterion | Result |
|---|---|
| CAR-01 connectivity | Passed |
| CAR-02 connectivity | Passed |
| Independent UE sessions | Passed |
| Concurrent ICMP requests | 120 |
| Successful ICMP responses | 120 |
| Packet loss | 0% |
| Additional observed UPF TX errors | 0 |
| PCC rule enforcement | Not validated |
| Multi-slice isolation | Not validated |
| Full restart resilience | Not validated |

The final validation confirms a functional
single-slice baseline for two simultaneous UEs.

It does not establish production-grade
availability or complete policy enforcement.

## 12. Operational Recommendations

- Verify gtp5g compatibility after kernel upgrades.
- Monitor kernel logs for recurring soft lockups.
- Verify NRF profile consistency after NF restarts.
- Verify PFCP association before testing UE traffic.
- Monitor UPF interface counters during validation.
- Verify UE registration and PDU session state.
- Preserve subscriber records during recovery.
- Investigate unresolved DNAI and PCC errors.
- Validate restart resilience in a dedicated test.
- Preserve the functional baseline before
  introducing additional configuration changes.

## 13. Conclusion

Phase 5 recovered and validated the baseline
5G user-plane connectivity for two independent
vehicle UEs.

The remaining incidents and limitations do not
invalidate the demonstrated baseline, but they
restrict the scope of functional acceptance.

Phase 6 can build upon this baseline while
preserving the documented operational constraints.
