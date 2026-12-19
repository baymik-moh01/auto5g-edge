# Phase 7 — Validation Results

Validation date: 18 December 2026.

## 1. Automated Validation

| Test | Expected | Actual |
|---|---|---|
| V1 baseline | 56/56 checks | PASS |
| V2 slicing validation | All checks passed | PASS |
| V3 QoS validation | All checks passed | PASS |
| UPF shell syntax | Valid | PASS |
| V1 and V2 regression | Preserved | PASS |
| V3 resource changes | UPF only | PASS |
| Configuration checksum | Updated | PASS |
| GitHub PR #24 checks | Successful | PASS |

## 2. Deployment Validation

| Test | Result |
|---|---|
| Argo CD synchronization | PASS |
| UPF rollout | PASS |
| Automatic QoS installation | PASS |
| PFCP association | PASS |
| Argo CD application health | PASS |

## 3. Network Slicing Validation

| Test | Result |
|---|---|
| CAR-01 registration | PASS |
| CAR-02 registration | PASS |
| CAR-01 Safety PDU | PASS |
| CAR-01 Telemetry PDU | PASS |
| CAR-02 Safety PDU | PASS |
| CAR-02 Telemetry PDU | PASS |
| Source-based routing | PASS |
| Edge connectivity from four sessions | PASS |

All four PDU sessions were successfully established.

Initial T3580 retransmissions recovered successfully.

## 4. Functional Application Validation

| Test | V1 | V2 | V3 |
|---|---|---|---|
| Vehicle registration | PASS | PASS | PASS |
| PDU establishment | PASS | PASS | PASS |
| Edge connectivity | PASS | PASS | PASS |
| Collision risk detection | PASS | PASS | PASS |
| SLOW_DOWN acknowledgement | PASS | PASS | PASS |
| SLOW_DOWN completion | PASS | PASS | PASS |
| RESUME acknowledgement | PASS | PASS | PASS |
| RESUME completion | PASS | PASS | PASS |
| Final vehicle positions | PASS | PASS | PASS |

## 5. Command Timing Observations

| Version | Command | ACK latency (ms) | Completion time (ms) |
|---|---|---:|---:|
| V1 | SLOW_DOWN | 108 | 1505 |
| V1 | RESUME | 126 | 3869 |
| V2 | SLOW_DOWN | 136 | 1534 |
| V2 | RESUME | 15 | 3709 |
| V3 | SLOW_DOWN | 226 | 1701 |
| V3 | RESUME | 122 | 3607 |

ACK latency is calculated between COMMAND_CREATED
and COMMAND_RECEIVED.

Completion time is calculated between
COMMAND_CREATED and COMMAND_COMPLETED.

All six generated commands across the three
functional runs completed successfully.

Application ACK latency is not equivalent
to network RTT.

These individual functional observations
are not a statistical performance comparison.

## 6. Runtime QoS Counters

| Class | Marked packets | Transmitted packets | Queue drops |
|---|---:|---:|---:|
| Safety | 2044 | 2044 | 0 |
| Telemetry | 908 | 908 | 0 |
| Total | 2952 | 2952 | 0 |

The packet-marking counters matched the
corresponding HTB class counters.

The two FQ-CoDel queues successfully
processed vehicle traffic.

## 7. Final Vehicle State

| Vehicle | Position | Status | Safety | Telemetry |
|---|---|---|---|---|
| CAR-01 | (200,100) | STOPPED | Active | Active |
| CAR-02 | (100,200) | STOPPED | Active | Active |

CAR-01 completed the SLOW_DOWN and RESUME commands.

Both vehicles reached their expected destinations.

## 8. Infrastructure Stability

No matching kernel lockup warnings were reported
during the final V3 functional validation window.

Earlier measurements were affected by
virtual machine instability.

## 9. Rejected Experiments

| Experiment | Status | Reason |
|---|---|---|
| SL0-2UE-0M-R1 | INVALID | Kernel lockups and timeout |
| V3 congestion pilot | INVALID | Kernel lockups and PDU connectivity failures |

Rejected experiments must not be included
in statistical performance comparisons.

## 10. Evidence

- [V1 events](integration/evidence/phase-7/v1-functional/events.json)
- [V1 vehicles](integration/evidence/phase-7/v1-functional/vehicles.json)
- [V2 events](integration/evidence/phase-7/v2-functional/events.json)
- [V2 vehicles](integration/evidence/phase-7/v2-functional/vehicles.json)
- [V3 events](integration/evidence/phase-7/v3-functional/events.json)
- [V3 vehicles](integration/evidence/phase-7/v3-functional/vehicles.json)
- [V3 QoS counters](integration/evidence/phase-7/v3-functional/qos-counters.txt)

## 11. Final Verdict

- Network slicing: FUNCTIONALLY VALIDATED.
- QoS deployment: VALIDATED.
- Runtime traffic classification: VALIDATED.
- Collision avoidance: VALIDATED.
- Performance improvement: PENDING.
- Scalability evaluation: PENDING.

Phase 7 functional acceptance criteria are satisfied.
