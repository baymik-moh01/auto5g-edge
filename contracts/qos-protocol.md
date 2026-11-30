# QoS experiment contract v1.0

## Scenarios
| ID | Configuration | Load |
|---|---|---|
| SL0 | V1 single Telemetry slice, both application streams on one PDU | No competing traffic |
| SL1 | V1 | Controlled competing traffic |
| SL2 | V2 two slices, no extra experimental enforcement | Same competing traffic |
| SL3 | V3 two slices, verified enforcement | Same competing traffic |

Also collect matched no-load measurements for V2 and V3 (record as SL2-NL and SL3-NL) to calculate per-configuration isolation indices. Start with two UEs; compare one and two for device-count evaluation; five only if resources permit. Keep UE count matched across configurations.

## Procedure
- Group 1 provides reachable N6 iPerf3 server and controlled bottleneck; Member 2 provides correctly bound UE test clients. In single-slice mode, test critical application traffic and competing traffic on same session.
- Fix payload sizes, frequencies, vehicle trajectories, command polling, bottleneck, traffic direction, offered rates and UE count. Group 1 and Member 4 choose rates after baseline and record them before comparisons. Verify comparable congestion and enforcement counters; record achieved traffic as well as offered load.
- Target 120 s per run, exclude first 30 s; up to five repetitions per selected condition. If time is insufficient, reduce repetitions transparently. Reset vehicle scenario between runs; define command sampling windows before experiments. Allow outstanding commands to reach their deadline before recording final outcomes.
- Record Git revision, versions, QoS rules, number of UEs, CPU/RAM, errors and timestamps. No network configuration changes during a run. Verify actual UPF traversal; do not measure management LAN by mistake.
- Measure RTT with ping or HTTP; distinguish the two in report. iPerf3 TCP/UDP throughput, UDP jitter and loss; bind clients to correct session. Record both streams. Use server clock for command ACK intervals; no cross-VM one-way subtraction without verified clock synchronization.

## Raw CSV format
```csv
run_id,scenario,git_revision,ue_count,slice,load_mbps,metric,value,unit,timestamp_utc
```
One observation per row. slice=safety,telemetry,baseline; baseline refers to shared single-slice data path (identify critical HTTP probes in experiment metadata). metric=rtt_ms,throughput_mbps,jitter_ms,loss_pct,command_ack_ms,command_complete_ms,cpu_pct,ram_mib. Use matching units ms,Mbit/s,%,MiB. Missing measurements: blank value plus documented failure, never substitute zero. Save run metadata including RTT probe type and direction separately. Store raw samples rather than only averages.

Command events CSV:
```csv
run_id,command_id,vehicle_id,created_at,received_ack_at,completed_ack_at,status
```
Times are Edge server timestamps. Missing ACK time blank. Record all generated commands, including failures. Include commands created during measurement window and evaluate their full deadline. ACK time includes polling and application processing; it is not radio latency.

## Metrics
- Mean and p95 RTT from raw samples; report sample count and repetition count.
- Delivery rate = commands with receipt ACK / all generated commands × 100.
- Receipt deadline success = commands with receipt ACK within 1000 ms of creation / all generated commands × 100. This proposed lab deadline is distinct from the 15 s execution timeout. Report completion time separately.
- Isolation index = critical-traffic p95 RTT under load / critical-traffic p95 RTT without load, same configuration and UE count. Near 1 indicates stable measured latency; not a guarantee. If denominator/sample unavailable, report N/A.
- Throughput, jitter, loss and CPU/RAM summaries. Report observed differences honestly, including no improvement.

## Deliverables
qos/scripts/ (measurement tools), qos/analysis/ (CSV and plots), qos/results/ (raw results and metadata), qos/graphs/ (figures), qos/protocol.md (actual run procedure referencing this contract). Independent local iPerf3 and synthetic CSV tests first; label synthetic results. Actual 5G tests require shared VMs. No Prometheus/Grafana required. UERANSIM does not reproduce radio scheduling or establish guaranteed URLLC performance.
