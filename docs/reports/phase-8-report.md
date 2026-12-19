# Phase 8 — Performance Evaluation and QoS Validation

## 1. Objective

Phase 8 evaluates the end-to-end performance of the Auto5G Edge
private 5G architecture and measures the effectiveness of network
slicing and differentiated QoS enforcement.

The experimental campaign focuses on:

- Network latency.
- Available bandwidth.
- Packet loss and jitter.
- Safety command reliability.
- Performance isolation under congestion.
- Impact of the number of connected vehicles.
- Infrastructure resource consumption.

## 2. Experimental Infrastructure

The experimental environment consists of two Ubuntu Server 24.04
virtual machines running on Microsoft Hyper-V.

| Component | VM1 — 5g-core | VM2 — 5g-ran |
|---|---|---|
| Virtual CPUs | 4 | 2 |
| Memory | 12 GB | 3 GB |
| Lab IP | 192.168.56.10 | 192.168.56.20 |
| Main software | K3s, free5GC, Edge | UERANSIM, vehicle agents |

Software components:

- free5GC v4.2.2.
- UERANSIM v3.3.0.
- FastAPI Edge application.
- Kubernetes and Argo CD.
- iPerf3.
- Linux traffic control (HTB and FQ-CoDel).
- Python measurement and analysis tools.

All accepted experiments were conducted using Git revision:

9d4af4959de3627c405c089070eb43267b5d50c3

## 3. Evaluated Configurations

| Configuration | Network slices | QoS enforcement |
|---|---|---|
| V1 | Single Telemetry slice | Shared 10 Mbps bottleneck |
| V2 | Safety and Telemetry | Shared 10 Mbps bottleneck |
| V3 | Safety and Telemetry | Differentiated HTB classes |

V1 uses a single PDU session per vehicle for both application
traffic types.

V2 and V3 establish two PDU sessions per vehicle, corresponding
to the Safety and Telemetry slices.

The V3 configuration implements differentiated bandwidth allocation
at the UPF N6 uplink.

| Traffic class | Guaranteed rate | Ceiling | Priority |
|---|---:|---:|---:|
| Shared bottleneck | 10 Mbps | 10 Mbps | — |
| Safety | 4 Mbps | 10 Mbps | 0 |
| Telemetry | 6 Mbps | 10 Mbps | 1 |

All three configurations use the same controlled 10 Mbps bottleneck.
This ensures that performance differences under congestion are not
caused by unequal configured link capacities.

## 4. Experimental Methodology

The main experiments use the following parameters:

| Parameter | Value |
|---|---|
| Experiment duration | 120 seconds |
| Warm-up excluded | 30 seconds |
| Repetitions per condition | 3 |
| Normal UE count | 2 |
| Additional UE count | 1 |
| UDP probe | 1 Mbps |
| Competing UDP load | 15 Mbps |
| RTT probe interval | 200 ms |
| Safety command deadline | 1000 ms |

The Edge state is reset between experiments. Vehicle startup is
synchronized, with application traffic released after the warm-up
period.

ICMP, HTTP and iPerf3 probes are explicitly bound to UE interfaces
or UE source IP addresses to ensure that measured traffic traverses
the 5G user plane.

TCP throughput is evaluated in separate experiments without competing
synthetic background traffic.

## 5. Experimental Campaign

| Scenario | Configuration | UE count | Load | Runs |
|---|---|---:|---:|---:|
| SL0 | V1 | 2 | 0 Mbps | 3 |
| SL0 | V1 | 1 | 0 Mbps | 3 |
| SL1 | V1 | 2 | 15 Mbps | 3 |
| SL2-NL | V2 | 2 | 0 Mbps | 3 |
| SL2 | V2 | 2 | 15 Mbps | 3 |
| SL3-NL | V3 | 2 | 0 Mbps | 3 |
| SL3 | V3 | 2 | 15 Mbps | 3 |
| TCP-SL0 | V1 | 2 | 0 Mbps | 3 |
| TCP-SL2-NL | V2 | 2 | 0 Mbps | 3 |
| TCP-SL3-NL | V3 | 2 | 0 Mbps | 3 |
| Total | | | | 30 |

The final datasets contain 21 main experiments and 9 dedicated
TCP experiments.

No measurement streams were rejected by the final analysis tool.

## 6. Latency Evaluation

Under congestion:

| Metric | V1 | V2 | V3 |
|---|---:|---:|---:|
| HTTP RTT p95 | 1294.626 ms | 1174.413 ms | 3.318 ms |
| ICMP RTT p95 | 1553.000 ms | 1549.450 ms | 1.058 ms |

Compared with V2, V3 reduces the observed HTTP RTT p95 by
approximately 99.72% and ICMP RTT p95 by approximately 99.93%.

RTT statistics describe successful responses. Measurement failures
and packet losses are evaluated separately.

![Latency comparison](phase-8-assets/graphs/01_latency_p95.png)

## 7. Packet Loss and UDP Performance

| Metric under congestion | V1 | V2 | V3 |
|---|---:|---:|---:|
| ICMP loss | 39.86% | 41.72% | 0% |
| HTTP failure rate | 8.55% | 2.63% | 0% |
| UDP probe loss | 41.16% | 41.30% | 0% |
| UDP probe throughput | 0.601 Mbps | 0.600 Mbps | 1.000 Mbps |
| UDP probe jitter | 4.234 ms | 4.258 ms | 0.274 ms |

The V3 configuration preserves the full offered 1 Mbps safety probe
rate in all three loaded repetitions.

The competing UDP traffic achieves approximately 8.637 Mbps in V3,
compared with 9.077 Mbps in V2. This reflects the prioritization
trade-off between safety and background traffic.

![Packet loss](phase-8-assets/graphs/02_loss.png)

![UDP performance](phase-8-assets/graphs/03_udp_performance.png)

## 8. TCP Throughput

Without competing synthetic load:

| Configuration | Mean TCP throughput |
|---|---:|
| V1 | 9.471 Mbps |
| V2 | 9.472 Mbps |
| V3 | 9.471 Mbps |

All three configurations achieve approximately 94.7% of the
configured bottleneck capacity.

No material reduction in TCP throughput is observed in this
specific no-load comparison.

![TCP throughput](phase-8-assets/graphs/04_tcp_throughput.png)

## 9. QoS Isolation

The isolation index is calculated as:

Isolation index = loaded RTT p95 / unloaded RTT p95

An index close to 1 indicates that the measured latency remains
close to its reference condition despite competing traffic.

| Protocol | V1 | V2 | V3 |
|---|---:|---:|---:|
| HTTP | 547.874 | 518.734 | 1.277 |
| ICMP | 1553.000 | 1581.071 | 1.060 |

The V3 results demonstrate effective performance isolation of the
Safety slice under the tested traffic conditions.

![Isolation index](phase-8-assets/graphs/05_isolation.png)

## 10. Safety Command Reliability

| Metric under congestion | V1 | V2 | V3 |
|---|---:|---:|---:|
| Generated commands | 11 | 24 | 6 |
| Received commands | 10 | 17 | 6 |
| Received within deadline | 6 | 12 | 6 |
| Delivery rate | 90.9% | 70.8% | 100% |
| Deadline success | 54.5% | 50.0% | 100% |
| Mean acknowledgement | 1032.3 ms | 768.1 ms | 72.3 ms |

Command generation depends on the vehicle and collision detection
scenario. Some V1 and V2 repetitions generated no commands.

These rates concern generated commands only and use their actual
denominators. They must not be interpreted as universal safety
guarantees.

V3 delivered all six generated commands within the configured
deadline during the three loaded repetitions.

![Safety commands](phase-8-assets/graphs/06_safety_commands.png)

## 11. Resource Consumption

CPU and RAM measurements were collected independently on the
Core and RAN virtual machines.

The results provide an indication of infrastructure overhead
for each configuration under both traffic conditions.

The complete measurements are available in the per-condition
and per-run statistical tables.

![Resource consumption](phase-8-assets/graphs/07_resources.png)

## 12. Impact of Connected Objects

The comparison between one and two vehicles was performed in
V1 without competing background traffic.

| Metric | 1 UE | 2 UEs |
|---|---:|---:|
| HTTP RTT p95 | 3.010 ms | 2.363 ms |
| ICMP RTT p95 | 0.914 ms | 1.000 ms |
| UDP throughput | 1 Mbps | 1 Mbps |
| UDP packet loss | 0% | 0% |
| Core CPU average | 12.624% | 13.301% |
| RAN CPU average | 52.122% | 53.881% |
| RAN RAM average | 410.581 MiB | 422.226 MiB |

The second vehicle introduces a small observed increase in RAN
resource consumption. Both conditions preserve the offered
UDP throughput.

The lower HTTP RTT observed with two UEs is not sufficient to
conclude that adding vehicles improves network performance.

![Connected objects](phase-8-assets/graphs/08_connected_objects.png)

## 13. Experimental Limitations

- The platform uses a simulated RAN rather than physical radio
  equipment.
- Only one and two connected vehicles were evaluated.
- Three repetitions were used per condition.
- The QoS enforcement point is the UPF N6 uplink.
- TCP and UDP throughput measurements represent different
  offered-traffic conditions.
- Command delivery statistics depend on generated events.
- The experiments demonstrate observed performance isolation,
  not a certified URLLC service or a universal latency guarantee.
- The 10 Mbps bottleneck is an intentionally controlled
  experimental constraint.

## 14. Conclusion

Phase 8 demonstrates that logical network slicing alone does not
guarantee performance isolation under congestion.

The differentiated QoS configuration substantially improves the
observed latency, packet loss, jitter and safety command delivery
of the Safety traffic while maintaining comparable TCP throughput
without competing background load.

The final V3 architecture integrates a Kubernetes-based private
5G Core, UERANSIM vehicle connectivity, Edge computing, network
slicing, QoS enforcement and GitOps deployment.

The results validate the proposed architecture within the scope
of the controlled experimental environment.

## 15. Experimental Evidence

- [Main condition statistics](phase-8-assets/main/per_condition.csv)
- [Main per-run statistics](phase-8-assets/main/per_run.csv)
- [Command results](phase-8-assets/main/commands.csv)
- [Isolation results](phase-8-assets/main/isolation.csv)
- [TCP condition statistics](phase-8-assets/tcp/per_condition.csv)
- [TCP per-run statistics](phase-8-assets/tcp/per_run.csv)
- [Main rejected streams](phase-8-assets/main/rejected.csv)
- [TCP rejected streams](phase-8-assets/tcp/rejected.csv)

Validation date: 19 December 2026.
