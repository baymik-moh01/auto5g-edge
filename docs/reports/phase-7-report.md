# Phase 7 — Network Slicing and QoS Enforcement

## 1. Objectives

Phase 7 extends the functional Auto5G Edge baseline
with network slicing and differentiated QoS enforcement.

The objectives are:

- Separate Safety and Telemetry traffic.
- Establish two PDU sessions per vehicle.
- Implement differentiated bandwidth allocation.
- Prioritize Safety traffic at the UPF N6 interface.
- Automate configuration deployment through GitOps.
- Validate end-to-end collision avoidance.

## 2. Network Configuration Versions

| Parameter | V1 | V2 | V3 |
|---|---|---|---|
| Vehicles | 2 | 2 | 2 |
| Network slices | 1 | 2 | 2 |
| PDU sessions | 2 | 4 | 4 |
| UPF instances | 1 | 1 | 1 |
| Additional N6 QoS enforcement | No | No | Yes |

V1 uses a shared Telemetry slice.

V2 introduces separate Safety and Telemetry slices.

V3 extends V2 with Linux traffic control enforcement
on the shared UPF N6 uplink.

## 3. Network Slicing

| Parameter | Safety | Telemetry |
|---|---|---|
| SST | 2 | 1 |
| SD | 000002 | 000001 |
| DNN | auto5g-safety | auto5g-telemetry |
| Address pool | 10.60.0.0/16 | 10.61.0.0/16 |

AMF, SMF, NSSF and UPF configurations were updated
to support both slices.

MongoDB subscriber profiles were provisioned with
the corresponding slice and DNN permissions.

Existing authentication credentials were preserved.

The two vehicles successfully established four
independent PDU sessions.

| Vehicle | Safety IP | Telemetry IP |
|---|---|---|
| CAR-01 | 10.60.0.1 | 10.61.0.1 |
| CAR-02 | 10.60.0.2 | 10.61.0.2 |

Source-based policy routing ensures that each
application flow uses its designated PDU session.

## 4. QoS Enforcement

V3 implements Hierarchical Token Bucket (HTB)
traffic shaping on the UPF eth0 interface.

A shared experimental bottleneck of 10 Mbps
is configured for vehicle uplink traffic.

| Traffic class | Rate | Ceiling | Priority |
|---|---|---|---|
| Shared bottleneck | 10 Mbps | 10 Mbps | - |
| Safety | 4 Mbps | 10 Mbps | 0 |
| Telemetry | 6 Mbps | 10 Mbps | 1 |

Both traffic classes use FQ-CoDel queues.

Safety receives higher priority when competing
for available excess bandwidth.

Traffic is classified using iptables packet marking.

| Source subnet | Packet mark | HTB class |
|---|---|---|
| 10.60.0.0/16 | 0x100/0xf00 | 1:11 |
| 10.61.0.0/16 | 0x200/0xf00 | 1:12 |

Packet marking is performed before source NAT
so that the original UE subnet remains identifiable.

Non-UE traffic is assigned to a separate default class.

This implementation provides experimental N6
uplink QoS enforcement. It does not implement
radio-level resource scheduling or establish
3GPP URLLC performance guarantees.

## 5. GitOps and CI/CD

The following Helm environments are available:

- gitops/environments/baseline/values.yaml
- gitops/environments/slicing/values.yaml
- gitops/environments/slicing-qos/values.yaml

The V3 configuration is implemented as a Helm
overlay applied on top of the V2 configuration.

QoS rules are automatically installed by the UPF
startup wrapper.

A configuration checksum triggers a UPF rollout
when the configuration changes.

The existing V1 and V2 configurations are preserved.

GitHub Actions validates all three configurations.

Validation results:

- V1 baseline: 56/56 checks passed.
- V2 slicing: all checks passed.
- V3 QoS: all configuration checks passed.
- UPF shell syntax: passed.
- GitHub pull request checks: passed.

The QoS implementation was merged through PR #24.

Merge commit: aa9bd8a.

Argo CD successfully synchronized the V3 configuration.

Automatic QoS installation was verified on a newly
created UPF pod.

## 6. Functional Validation

Validation date: 18 December 2026.

All three configurations successfully executed
the collision avoidance scenario.

| Test | V1 | V2 | V3 |
|---|---|---|---|
| Vehicle registration | PASS | PASS | PASS |
| PDU session establishment | PASS | PASS | PASS |
| Edge connectivity | PASS | PASS | PASS |
| Collision risk detection | PASS | PASS | PASS |
| SLOW_DOWN command | PASS | PASS | PASS |
| RESUME command | PASS | PASS | PASS |
| Vehicles reached destinations | PASS | PASS | PASS |

## 7. Command Timing Observations

The Edge application records millisecond UTC timestamps.

ACK latency is measured between COMMAND_CREATED
and COMMAND_RECEIVED.

Completion time is measured between COMMAND_CREATED
and COMMAND_COMPLETED.

| Version | Command | ACK latency | Completion time |
|---|---|---|---|
| V1 | SLOW_DOWN | 108 ms | 1505 ms |
| V1 | RESUME | 126 ms | 3869 ms |
| V2 | SLOW_DOWN | 136 ms | 1534 ms |
| V2 | RESUME | 15 ms | 3709 ms |
| V3 | SLOW_DOWN | 226 ms | 1701 ms |
| V3 | RESUME | 122 ms | 3607 ms |

All commands were successfully acknowledged and completed.

These observations originate from individual
functional runs without controlled competing load.

They must not be interpreted as a statistically
valid performance comparison.

## 8. Runtime QoS Verification

During the final V3 functional test, the following
UPF counters were observed:

| Metric | Safety | Telemetry |
|---|---|---|
| Marked packets | 2044 | 908 |
| HTB transmitted packets | 2044 | 908 |
| Transmitted bytes | 319376 | 148551 |
| Queue drops | 0 | 0 |

Total classified packets: 2952.

The packet-marking counters matched the corresponding
HTB class counters.

This confirms that vehicle traffic was correctly
classified into its designated QoS class.

## 9. Infrastructure Incidents

Earlier performance experiments were affected by
virtual machine kernel soft lockups.

An initial V1 measurement run and a V3 congestion
pilot were invalidated due to timing and connectivity
failures.

A UPF rollout also required SMF recreation to resolve
the new UPF IP and restore PFCP association.

These incidents were recovered for functional testing.

No kernel soft lockup was reported during the final
V3 functional validation window.

Infrastructure instability remains a risk for
long-duration performance experiments.

## 10. Evidence

Raw functional validation evidence is available in:

../integration/evidence/phase-7/

- v1-functional/events.json
- v1-functional/vehicles.json
- v2-functional/events.json
- v2-functional/vehicles.json
- v3-functional/events.json
- v3-functional/vehicles.json
- v3-functional/qos-counters.txt

## 11. Conclusion

Phase 7 successfully implements and functionally
validates network slicing and N6 QoS enforcement.

The platform supports two vehicles, two network
slices and four independent PDU sessions.

QoS configuration is reproducible through Helm,
GitHub Actions and Argo CD.

The next phase will evaluate latency, throughput,
jitter, packet loss, resource consumption and
scalability under controlled experimental conditions.

Comparable bottleneck configurations and repeated
measurements are required before drawing conclusions
about the performance benefits of V3.

Phase 7 functional implementation: COMPLETE.
Formal performance evaluation: PENDING.

## 12. Supporting Documentation

- [Architecture](../architecture/phase-7-slicing-qos.md)
- [Reproduction guide](../phase-7-reproduction-guide.md)
- [Validation results](../phase-7-validation-results.md)
- [Incident and recovery report](../integration/phase-7-recovery-and-incidents.md)
- [Raw evidence](../integration/evidence/phase-7/)
