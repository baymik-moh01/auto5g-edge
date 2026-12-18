# QoS run procedure — Member 4

This file describes **how** the QoS experiments are actually run.
The rules (scenarios, metrics, CSV format, deadlines) are defined in
[`contracts/qos-protocol.md`](../contracts/qos-protocol.md), which remains the reference.

Status: **DRAFT** — values marked **TBD** are agreed with Group 1 after baseline testing.

---

## 1. Tools

See [`README.md`](README.md) for the commands.

| Script | Measures |
|---|---|
| `start_run.py` | creates `qos/results/<run_id>/run.json`: conditions, Git revision, repetition, explicit start time |
| `ping_rtt.py` | ICMP RTT samples, ICMP loss after warm-up |
| `http_rtt.py` | HTTP RTT samples to the Edge, request failure rate after warm-up |
| `iperf_test.py` | TCP or UDP throughput, UDP jitter / loss, role probe or load (warm-up omitted with `-O`) |
| `resources.py` | CPU / RAM, one stream per VM |
| `commands.py` | command receipt / completion delays (Edge server clock) |
| `analysis/analyse.py` | per-run and per-condition statistics, command rates, isolation index |

Each stream keeps its identity (protocol, role, source VM, UE, slice) in a `.meta.json` file;
the contract CSV format is unchanged. Failed measurements: empty values, status `failed`, non-zero exit code.

## 2. Fixed parameters

| Parameter | Value |
|---|---|
| Run duration | 120 s |
| Warm-up excluded in analysis | first 30 s |
| Repetitions | 5 target, minimum 3 (reductions documented) |
| RTT probes | ping (ICMP) and HTTP GET, 1 every 200 ms (`--interval 0.2`) for the whole run, ≈ 600 samples each |
| UDP probe | iPerf3 UDP, **1 Mbit/s (TBD)**, 120 s, on the measured slice |
| Competing load L | iPerf3 UDP on the Telemetry session, **TBD (proposal: ~150 % of bottleneck)** |
| Bottleneck | tc/HTB on N6, **TBD (Group 1)** |
| UE count | 2 first, then 1 for comparison; 5 only if resources allow |

## 3. Run naming

`<scenario>-<ue>UE-<load>M-R<rep>` — examples: `SL0-2UE-0M-R1`, `SL1-2UE-30M-R3`, `SL3-NL-2UE-0M-R2`.
The repetition number is also recorded explicitly in `run.json`.

## 4. Before each session

1. Group 1 confirms the deployed configuration (V1, V2 or V3) and freezes the network.
2. Record the deployed Git revision (short hash synced by Argo CD); it is passed once to `start_run.py`.
3. Check clock synchronisation of VM1 and VM2 (`timedatectl`).
4. On VM2, identify UE interfaces and addresses with the Member 2 script
   `ueransim/scripts/discover_sessions.py` or `ip -br -4 addr | grep tun`:
   interfaces `car01tun<N>` / `car02tun<N>`, slice given by the pool
   (Safety 10.60.0.0/16, Telemetry 10.61.0.0/16).
5. Check UPF traversal: `sudo tcpdump -i car01tun0 icmp` while a test ping runs,
   and a capture on the UPF/N6 side by Group 1. No measurement on the management LAN.
6. Check the iPerf3 servers on N6 (one port per simultaneous flow, e.g. 5201 probe, 5202 load) is reachable from the UE interface.

## 5. Running one test

1. `start_run.py` creates the run with a start time ~20 s later.
2. All tools are launched before that time; they wait and start together:
   - **RTT probes** on the measured session (Telemetry/baseline for SL0/SL1, Safety for SL2/SL3):
     ICMP (`ping_rtt.py`) towards an address behind the UPF that answers ping, and HTTP
     (`http_rtt.py`) towards the Edge ClusterIP (phase 6: `http://10.43.250.218:8000`);
   - **UDP probe** (1 Mbit/s, role `probe`) on the measured session;
   - **competing load** (role `load`, SL1/SL2/SL3 only) from the Telemetry session;
   - **CPU/RAM** on VM1 and on VM2 (separate streams);
   - **command delays** on VM1 (`commands.py`), which keeps polling 15 s after the end.
3. Check every exit code (0 ok, 1 failure, 2 warning); a failed stream is re-run, never replaced by 0.
   A warning from `commands.py` (incomplete collection or Edge timestamps in whole seconds)
   is reported with the results.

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
| `qos/results/<run_id>/run.json` | run conditions and explicit start time |
| `qos/results/<run_id>/<stream_id>.csv` | raw measurements (contract format) |
| `qos/results/<run_id>/<stream_id>.meta.json` | protocol, role, source VM, UE, interface, status, error |
| `qos/results/<run_id>/commands.csv` | command events (Edge server timestamps) |
| `qos/analysis/output/` | per-run, per-condition, commands, isolation, rejected tables |
| `qos/graphs/` | final figures |

QoS rules (tc classes) and offered vs achieved load are noted in `run.json` (`notes`) and in the iPerf3 load stream.

Local test data is labelled `LOCAL` and is not stored in `qos/results/`.

## 8. Open points

- [ ] Group 1: bottleneck rate, competing load L, tc classes
- [ ] Group 1: an ICMP-reachable address behind the UPF (the Edge ClusterIP does not answer ping) and iPerf3 server address on N6
- [ ] Group 1: how to read the deployed Git revision
- [ ] Group 1: measurement time windows
- [ ] Member 2: binding of probes to Safety / Telemetry interfaces
- [ ] Group 1: confirm `GET /events` is reachable from VM1 for `commands.py`
- [ ] Group 1: Edge event timestamps with milliseconds (`feature/edge-server` currently writes whole seconds)
