# Phase 10 — Scalability and Multi-UE Performance Evaluation

## 1. Objective

Phase 10 extends the experimental validation of Auto5G Edge
from two simulated vehicles to twenty simulated UEs.

The objectives are:

- Validate multi-UE registration and PDU session establishment.
- Evaluate network performance under increasing offered load.
- Observe Safety and Telemetry traffic under congestion.
- Identify infrastructure resource limitations.
- Validate corrective actions through an additional experiment.

## 2. Experimental environment

| Component | Configuration |
|---|---|
| Hypervisor | Microsoft Hyper-V |
| Core VM | 4 vCPU, 11 GiB RAM |
| RAN VM | 2 vCPU, 2.8 GiB RAM |
| Core | free5GC v4.2.2 |
| RAN | UERANSIM v3.3.0 |
| Network architecture | Two slices, shared UPF |
| Bottleneck | 10 Mbit/s |
| Safety HTB rate | 4 Mbit/s |
| Telemetry HTB rate | 6 Mbit/s |

## 3. Subscriber provisioning

Eighteen additional experimental subscribers were provisioned
using the existing two-slice subscription profile.

Each UE was assigned a unique IMSI and two PDU sessions.

The existing CAR-01 and CAR-02 subscribers were preserved.

Temporary cloned authentication parameters were used exclusively
within the isolated laboratory. Private UE configurations and
authentication secrets are excluded from the repository.

## 4. Experimental methodology

Three progressive conditions were evaluated:

| Condition | UEs | PDU sessions | Nominal UDP load |
|---|---:|---:|---:|
| SC5 | 5 | 10 | 5 Mbit/s |
| SC10 | 10 | 20 | 10 Mbit/s |
| SC20 | 20 | 40 | 20 Mbit/s |

Each UE generated a nominal 1 Mbit/s UDP Telemetry flow
for 30 seconds.

Concurrent ICMP probes measured Safety RTT and packet loss.

These tests used UERANSIM network traffic rather than
twenty autonomous vehicle agents.

## 5. Experimental results

| Metric | 5 UEs | 10 UEs | 20 UEs |
|---|---:|---:|---:|
| PDU sessions | 10 | 20 | 40 |
| UDP received (Mbit/s) | 4.999 | 9.673 | 9.654 |
| UDP loss (%) | 0 | 3.246 | 47.678 |
| UDP jitter (ms) | 0.951 | 1.482 | 7.853 |
| Safety mean RTT (ms) | 1.066 | 1.590 | 1.991 |
| Safety P95 RTT (ms) | 2.740 | 4.310 | 6.340 |
| Safety ICMP loss (%) | 0 | 0 | 0.051 |

### 5.1 Throughput

![Scalability throughput](phase-10-assets/graphs/01_scalability_throughput.png)

The aggregate Telemetry throughput approached the configured
10 Mbit/s bottleneck as offered load increased.

### 5.2 Packet loss

![Scalability packet loss](phase-10-assets/graphs/02_scalability_loss.png)

Telemetry experienced substantial packet loss under overload,
while Safety ICMP loss remained comparatively low.

### 5.3 Latency and jitter

![Scalability latency](phase-10-assets/graphs/03_scalability_latency_jitter.png)

Safety P95 RTT remained below 7 ms during the initial
experimental conditions.

### 5.4 PDU session scalability

![PDU sessions](phase-10-assets/graphs/04_pdu_sessions.png)

Twenty UEs successfully established forty PDU sessions
during the initial campaign.

## 6. Resource incident

Two seconds after completion of the initial twenty-UE experiment,
the SMF was terminated by a memory cgroup OOM event.

The UPF subsequently entered CrashLoopBackOff, with an error
indicating that a GTP interface already existed.

See the dedicated incident report for detailed observations.

## 7. Corrective action

The UPF pod was recreated and SMF resources were increased.

| Resource | Before | After |
|---|---|---|
| CPU request | 100m | 250m |
| CPU limit | 200m | 1 |
| Memory request | 128Mi | 512Mi |
| Memory limit | 256Mi | 1Gi |

The corrected configuration was added to the V3 QoS Helm
overlay to preserve the tested V1 and V2 resource configurations.

## 8. Stability retest

A second twenty-UE experiment used sixty seconds of
Telemetry traffic and concurrent Safety probes.

| Metric | Initial | Retest |
|---|---:|---:|
| UDP test duration (s) | 30 | 60 |
| PDU sessions | 40 | 40 |
| UDP received (Mbit/s) | 9.654 | 9.641 |
| UDP loss (%) | 47.678 | 49.539 |
| UDP jitter (ms) | 7.853 | 5.058 |
| Safety mean RTT (ms) | 1.991 | 1.889 |
| Safety P95 RTT (ms) | 6.340 | 5.970 |
| Safety ICMP loss (%) | 0.051 | 0 |
| SMF OOM observed | Yes | No |
| UPF failure observed | Yes | No |

![SMF resizing comparison](phase-10-assets/graphs/05_smf_resizing_comparison.png)

Observed SMF resource peaks during the retest were
390 millicores and 178 MiB of memory.

No additional SMF or UPF restart was observed during
the retest and subsequent observation period.

## 9. Limitations

- One run per initial condition was performed.
- The number of UEs and offered load increased together.
- Initial and retest durations differed.
- UPF recovery and SMF resizing were combined interventions.
- UDP Telemetry and ICMP Safety measurements use different protocols.
- No physical radio access network or real autonomous vehicles were used.
- The tests do not establish long-term capacity or URLLC guarantees.

## 10. Conclusion

The laboratory successfully established forty PDU sessions across
twenty simulated UEs and demonstrated differentiated network behavior
under congestion.

A resource limitation was identified and corrected, followed by
a successful short-duration stability retest.

The results provide an exploratory assessment of scalability,
rather than a certified maximum network capacity.
