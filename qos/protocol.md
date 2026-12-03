# QoS run procedure — Member 4

This file describes **how** the QoS experiments are actually run.
The rules (scenarios, metrics, CSV format, deadlines) are defined in
[`contracts/qos-protocol.md`](../contracts/qos-protocol.md), which remains the reference.

Status: **DRAFT** — values marked **TBD** are agreed with Group 1 after baseline testing.

---

## 1. Tools

| Script | Measures | Output |
|---|---|---|
| `qos/scripts/ping_rtt.py` | RTT samples (`rtt_ms`), ping loss (`loss_pct`) | raw CSV, one row per sample |
| `qos/scripts/iperf_test.py` | TCP throughput, UDP throughput / jitter / loss | raw CSV, receiver-side values |
| `qos/analysis/analyse.py` | count, mean, p95, max per run and metric; graphs | `summary.csv`, PNG |

All scripts take `--run-id`, `--scenario`, `--git-revision`, `--ue-count`, `--slice`, `--load-mbps`, `--output`.
`ping_rtt.py --interface <tun>` and `iperf_test.py --bind <ue_ip>` force traffic through the UE session.
A failed measurement is written as an empty value, never as 0.

## 2. Fixed parameters

| Parameter | Value |
|---|---|
| Run duration | 120 s |
| Warm-up excluded in analysis | first 30 s |
| Repetitions | 5 target, minimum 3 (reductions documented) |
| RTT probe | ping (ICMP), 1 every 200 ms → `--count 600 --interval 0.2` |
| UDP probe | iPerf3 UDP, **1 Mbit/s (TBD)**, 120 s, on the measured slice |
| Competing load L | iPerf3 UDP on the Telemetry session, **TBD (proposal: ~150 % of bottleneck)** |
| Bottleneck | tc/HTB on N6, **TBD (Group 1)** |
| UE count | 2 first, then 1 for comparison; 5 only if resources allow |

## 3. Run naming

`<scenario>-<ue>UE-<load>M-R<rep>` — examples: `SL0-2UE-0M-R1`, `SL1-2UE-30M-R3`, `SL3-NL-2UE-0M-R2`.

## 4. Before each session

1. Group 1 confirms the deployed configuration (V1, V2 or V3) and freezes the network.
2. Record the deployed Git revision (short hash synced by Argo CD).
3. On VM2, identify UE interfaces and addresses: `ip -br addr | grep uesimtun`
   (Safety pool 10.60.0.0/16, Telemetry pool 10.61.0.0/16).
4. Check UPF traversal: `sudo tcpdump -i <uesimtun> icmp` while a test ping runs,
   and a capture on the UPF/N6 side by Group 1. No measurement on the management LAN.
5. Check the iPerf3 server on N6 is reachable from the UE interface.

## 5. Running one test

For each run, started at the same time:

- **RTT probe** on the measured session (Telemetry for SL0/SL1, Safety for SL2/SL3):
  `python3 qos/scripts/ping_rtt.py --target <edge_n6_ip> --interface <tun> --count 600 --interval 0.2 ...`
- **UDP probe** on the measured session:
  `python3 qos/scripts/iperf_test.py --mode udp --bitrate 1M --duration 120 --server <iperf_n6_ip> --bind <ue_ip> ...`
- **Competing load** (SL1, SL2, SL3 only) from the Telemetry session at L Mbit/s for 120 s.
- **CPU/RAM** recorded on VM1 and VM2 during the run.

TCP throughput is measured in separate runs, without competing load.
Wait ~10 s between runs; reset the vehicle scenario between runs.

## 6. Run order

| Configuration | Runs |
|---|---|
| V1 baseline | SL0 (2 UE, then 1 UE), then SL1 |
| V2 slicing | SL2-NL, then SL2 |
| V3 slicing + QoS | SL3-NL, then SL3 |

**SL0 is measured before the baseline is changed.** No configuration change during a session.

## 7. Recorded files

| File | Content |
|---|---|
| `qos/results/results.csv` | all raw measurements (contract format) |
| `qos/results/commands.csv` | command events from Edge server timestamps |
| `qos/results/runs.csv` | metadata per run: date, configuration, Git revision, probe type (ICMP/HTTP) and direction, offered and achieved load, QoS rules, UE interfaces, errors |
| `qos/graphs/` | final figures |

Local test data is labelled `LOCAL` and is not stored in `qos/results/`.

## 8. Open points

- [ ] Group 1: bottleneck rate, competing load L, tc classes
- [ ] Group 1: Edge and iPerf3 server addresses on N6
- [ ] Group 1: how to read the deployed Git revision
- [ ] Group 1: measurement time windows
- [ ] Member 2: binding of probes to Safety / Telemetry interfaces
- [ ] Member 4: `--port` option (several iPerf3 flows at once), warm-up exclusion in analysis, CPU/RAM script, command delays from `GET /events`
