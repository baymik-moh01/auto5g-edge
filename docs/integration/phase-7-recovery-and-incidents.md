# Phase 7 — Recovery and Incident Report

Date: 18 December 2026.

## 1. Incident Summary

| ID | Incident | Status |
|---|---|---|
| INC-01 | VM kernel soft lockups | Residual risk |
| INC-02 | Stale UPF IP in SMF | Recovered |
| INC-03 | PDU session retransmissions | Recovered |
| INC-04 | Edge startup delay | Recovered |
| INC-05 | V1 performance run failure | Invalidated |
| INC-06 | V3 congestion pilot failure | Invalidated |

## 2. INC-01 — Virtual Machine Instability

Both virtual machines experienced kernel
soft lockups and timing-related failures.

Observed symptoms:

- SSH responsiveness degradation.
- RCU stalls and watchdog warnings.
- Delayed execution of scheduled commands.
- ICMP and iPerf3 measurement timeouts.
- Loss of simulated radio connectivity.

VirtualBox was upgraded from 7.2.0 to 7.2.24.

The upgrade did not eliminate the issue.

The underlying root cause has not been
conclusively established.

Mitigation:

- Preserve VM backups.
- Avoid unnecessary concurrent workloads.
- Monitor kernel logs during experiments.
- Reject measurements affected by timing failures.

Status: residual risk.

## 3. INC-02 — Stale UPF Address in SMF

A UPF rollout changed its pod IP address.

The SMF startup wrapper had resolved the
previous UPF address during initialization.

Recovery:

1. Wait for the new UPF rollout.
2. Recreate the SMF pod.
3. Verify the new UPF address.
4. Confirm successful PFCP association.

Final V3 addresses:

- UPF: 10.42.0.252
- SMF: 10.42.0.253

PFCP association was successfully established.

Status: recovered.

## 4. INC-03 — PDU Session Retransmissions

During final V3 startup, both vehicles
experienced T3580 retransmissions.

Subsequent PDU establishment attempts succeeded.

All four PDU sessions and corresponding
tunnel interfaces became operational.

Status: recovered.

## 5. INC-04 — Edge Startup Delay

Following Edge pod recreation, the first
HTTP health requests temporarily failed.

Subsequent requests succeeded.

The application state was successfully reset.

Mitigation: verify application health before
releasing the shared vehicle start gate.

Status: recovered.

## 6. INC-05 — V1 Performance Run Failure

Run: SL0-2UE-0M-R1.

Observed incidents:

- Core VM soft lockups of 25-29 seconds.
- RAN VM soft lockup of approximately 132 seconds.
- Vehicle start gate released outside the test window.
- ICMP and UDP measurements timed out.

The experiment was rejected.

Status: invalidated.

## 7. INC-06 — V3 Congestion Pilot Failure

The pilot generated concurrent UDP traffic
on Safety and Telemetry sessions.

Observed incidents:

- RAN VM soft lockups of approximately 158 seconds.
- Core VM soft lockup of approximately 28 seconds.
- PDU session connectivity failures.
- iPerf3 interruption and timeout.

UPF counters confirmed packet classification
and queue activity.

However, measurement timing was invalid.

The experiment cannot establish performance
isolation or throughput improvements.

Status: invalidated.

## 8. Final Recovery Validation

The final V3 functional test confirmed:

- Successful PFCP association.
- Four PDU sessions.
- Edge connectivity.
- Automatic QoS installation.
- Correct packet classification.
- Successful collision avoidance.
- Healthy and synchronized Argo CD applications.

No matching kernel lockup warnings were reported
during the final functional validation window.

## 9. Phase 8 Recommendations

- Establish stable experimental conditions.
- Use equivalent bottlenecks across versions.
- Record experiment timestamps.
- Record deployed Git revisions.
- Separate invalid and valid measurements.
- Repeat valid experiments.
- Document infrastructure limitations.

Infrastructure instability remains a risk
for formal performance evaluation.
