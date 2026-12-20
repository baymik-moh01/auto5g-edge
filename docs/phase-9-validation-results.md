# Phase 9 — Final Integration Validation Results

Validation date: 20 December 2026.

## 1. Functional validation

| Test | Result |
|---|---|
| K3s recovery after VM restart | PASS |
| Kubernetes node readiness | PASS |
| Argo CD application health | PASS |
| SMF-UPF PFCP association | PASS |
| gNB NG Setup | PASS |
| Registration of two UEs | PASS |
| Establishment of four PDU sessions | PASS |
| Source-based policy routing | PASS |
| Edge access from four UE addresses | PASS |
| Synchronized vehicle startup | PASS |
| Live dashboard visualization | PASS |
| Collision risk detection | PASS |
| SLOW_DOWN command | PASS |
| RESUME command | PASS |
| QoS traffic classification | PASS |
| Disconnected vehicle detection | PASS |
| Clean RAN shutdown | PASS |

## 2. PDU sessions

| Vehicle | Traffic | IP address | Interface | Routing table |
|---|---|---|---|---|
| CAR-01 | Safety | 10.60.0.1 | car01tun0 | 2002 |
| CAR-01 | Telemetry | 10.61.0.1 | car01tun1 | 2001 |
| CAR-02 | Safety | 10.60.0.2 | car02tun0 | 2004 |
| CAR-02 | Telemetry | 10.61.0.2 | car02tun1 | 2003 |

Both vehicles started at 17:09:29.051 UTC.

## 3. Safety command validation

| Command | Action | Reception delay | Creation-to-completion | Status |
|---|---|---|---|---|
| CMD-001 | SLOW_DOWN | 4 ms | 1406 ms | COMPLETED |
| CMD-002 | RESUME | 2 ms | 3608 ms | COMPLETED |

Both generated commands were acknowledged and completed.

The reception delays are calculated from Edge event
timestamps, not from one-way radio latency measurements.

Observed command reception rate: 100% (2/2).

Observed command completion rate: 100% (2/2).

## 4. Vehicle simulation results

CAR-01 reduced its speed from 10 m/s to 3 m/s
following the SLOW_DOWN command.

It subsequently resumed its nominal speed of 10 m/s.

Both vehicles reached their intended final positions.

| Vehicle | Final position (m) | Speed | Status |
|---|---|---|---|
| CAR-01 | (200, 100) | 0 m/s | STOPPED |
| CAR-02 | (100, 200) | 0 m/s | STOPPED |

No telemetry, safety or acknowledgement errors were
reported in the observed vehicle-agent logs.

## 5. QoS verification

| Metric | Safety | Telemetry |
|---|---|---|
| HTB class | 1:11 | 1:12 |
| Classified packets | 15540 | 6502 |
| Transmitted bytes | 2378217 | 1070538 |
| Dropped packets | 0 | 0 |

The iptables and HTB packet counters match for both
traffic classes.

These cumulative counters validate traffic classification.
They are not independent congestion benchmarks.

Performance isolation under congestion was evaluated
during Phase 8.

## 6. Stale-data validation

CAR-01 was disconnected while CAR-02 remained active.

The dashboard correctly displayed CAR-01 as STALE,
preserving its last known position and command history.

The Edge API remained healthy and continued receiving
CAR-02 telemetry and safety messages.

## 7. Shutdown validation

After stopping both vehicles and the gNB:

- No UERANSIM processes remained.
- No vehicle agent processes remained.
- No vehicle TUN interfaces remained.
- Only default Linux routing rules remained.

## 8. Raw evidence

- [Final events](reports/phase-9-assets/evidence/events-final.json)
- [Final vehicle states](reports/phase-9-assets/evidence/vehicles-final.json)
- [Stale vehicle states](reports/phase-9-assets/evidence/vehicles-stale.json)
- [QoS counters](reports/phase-9-assets/evidence/qos-final.txt)
- [Argo CD status](reports/phase-9-assets/evidence/argocd-status.txt)

## 9. Conclusion

All planned Phase 9 functional integration tests passed
in the controlled two-vehicle experimental environment.
