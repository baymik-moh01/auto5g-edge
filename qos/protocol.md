# QoS run procedure — Member 4

This file describes **how** the QoS experiments are actually run.
The rules (scenarios, metrics, CSV format, deadlines) are defined in
[`contracts/qos-protocol.md`](../contracts/qos-protocol.md), which remains the reference.
Network settings come from the Phase 7 documentation
([`docs/architecture/phase-7-slicing-qos.md`](../docs/architecture/phase-7-slicing-qos.md)).

Status: **DRAFT v0.3** — traffic parameters set from Phase 7; one open point blocks a fair
SL1/SL2 vs SL3 comparison (section 4).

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
| `commands.py` | command receipt / completion delays (Edge server clock, milliseconds) |
| `analysis/analyse.py` | per-run and per-condition statistics, command rates, isolation index |

Each stream keeps its identity (protocol, role, source VM, UE, slice) in a `.meta.json` file;
the contract CSV format is unchanged. Failed measurements: empty values, status `failed`, non-zero exit code.

## 2. Network under test (Phase 7)

| Item | Value |
|---|---|
| Configurations | V1 baseline (Telemetry only), V2 dual slice, V3 dual slice + QoS |
| UE pools | Safety 10.60.0.0/16 (SST 2), Telemetry 10.61.0.0/16 (SST 1) |
| Sessions in V2/V3 | 4 PDU sessions: Safety and Telemetry for CAR-01 and CAR-02 |
| UE interfaces | `car01tun<N>` / `car02tun<N>`; slice identified by the address pool |
| Edge (HTTP) | ClusterIP `http://10.43.250.218:8000` (does not answer ICMP) |
| QoS enforcement point | UPF, **N6 uplink** (UPF `eth0` towards the data network) |
| Classification | original UE source subnet, before source NAT |

V3 HTB hierarchy on the N6 uplink:

| Class | Rate | Ceiling | Priority | Leaf queue |
|---|---|---|---|---|
| 1:1 root | 1 Gbit/s | 1 Gbit/s | — | — |
| 1:10 UE bottleneck | 10 Mbit/s | 10 Mbit/s | — | — |
| 1:11 Safety | 4 Mbit/s | 10 Mbit/s | 0 (highest) | FQ-CoDel |
| 1:12 Telemetry | 6 Mbit/s | 10 Mbit/s | 1 | FQ-CoDel |
| 1:99 default (non-UE) | 990 Mbit/s | 1 Gbit/s | — | — |

Consequences for the measurements:
- all measured and competing traffic must be sent **uplink** (UE → N6), which is the default
  direction of the iPerf3 client and of the RTT probe requests;
- every probe must be **bound to the UE address** of the measured slice (`--bind`, `--interface`):
  unbound traffic would not be classified into the Safety or Telemetry class;
- RTT = shaped uplink + unshaped downlink: queueing appears on the uplink part only.

## 3. Fixed parameters

| Parameter | Value |
|---|---|
| Run duration | 120 s |
| Warm-up excluded in analysis | first 30 s |
| Repetitions | 5 target, minimum 3 (reductions documented) |
| RTT probes | ping (ICMP) and HTTP GET, 1 every 200 ms (`--interval 0.2`) for the whole run, ≈ 600 samples each |
| UDP probe | iPerf3 UDP **1 Mbit/s**, uplink, on the measured slice (well below the 4 Mbit/s Safety guarantee) |
| Competing load L | iPerf3 UDP **15 Mbit/s**, uplink, from a Telemetry session (≈ 150 % of the 10 Mbit/s bottleneck) |
| Bottleneck | **10 Mbit/s**, HTB class 1:10 on the N6 uplink — must be identical in SL1, SL2 and SL3 (section 4) |
| UE count | 2 first, then 1 for comparison; 5 only if resources allow |

Measured session per scenario:

| Scenario | Configuration | Probe session | Competing load |
|---|---|---|---|
| SL0 | V1 | Telemetry (baseline) | none |
| SL1 | V1 | Telemetry (baseline) | 15 Mbit/s on the same session type (single slice) |
| SL2-NL / SL2 | V2 | Safety | none / 15 Mbit/s on Telemetry |
| SL3-NL / SL3 | V3 | Safety | none / 15 Mbit/s on Telemetry |

Expected result to test in SL3: with Telemetry saturated, the Safety probe (1 Mbit/s of its
4 Mbit/s guarantee, priority 0) keeps a p95 RTT close to SL3-NL, i.e. an isolation index close to 1.
Any other outcome is reported as observed.

## 4. Bottleneck consistency (open point)

The HTB hierarchy is installed only by the V3 overlay. Without a bottleneck in V1 and V2, the
15 Mbit/s load would not create congestion in SL1 and SL2, and SL1/SL2 would look better than SL3
only because they have no queue. The contract requires a controlled bottleneck and the same load
in SL1, SL2 and SL3.

Requested from Group 1: a **bottleneck-only** variant for V1 and V2 — the same 10 Mbit/s class
on the N6 uplink with **one FQ-CoDel queue for all UE traffic**, no Safety/Telemetry split and no
priority. The only difference between SL2 and SL3 is then the Safety priority.

Until this variant exists, SL1 and SL2 are not run as comparison points for SL3; SL0, SL2-NL,
SL3-NL and SL3 can be measured.

## 5. Run naming

`<scenario>-<ue>UE-<load>M-R<rep>` — examples: `SL0-2UE-0M-R1`, `SL1-2UE-15M-R3`, `SL3-NL-2UE-0M-R2`.
The repetition number is also recorded explicitly in `run.json`.

## 6. Before each session

1. Group 1 deploys the configuration (V1, V2 or V3) through Argo CD and freezes the network.
2. Record the deployed Git revision; it is passed once to `start_run.py`.
3. In V3 (and the bottleneck-only variant), record the HTB classes and counters
   (`tc -s class show dev eth0` in the UPF pod) before and after each session.
4. Check clock synchronisation of VM1 and VM2 (`timedatectl`).
5. On VM2, identify UE interfaces and addresses with the Member 2 script
   `ueransim/scripts/discover_sessions.py` or `ip -br -4 addr | grep tun`.
6. Check UPF traversal: `sudo tcpdump -i <ue_interface> icmp` while a test ping runs,
   and a capture on the UPF/N6 side by Group 1. No measurement on the management LAN.
7. Check that the iPerf3 servers on the N6 side (5201 probe, 5202 load) and the Edge are reachable
   from the UE interfaces.

## 7. Running one test

1. `start_run.py` creates the run with a start time ~20 s later.
2. All tools are launched before that time; they wait and start together:
   - **RTT probes** on the measured session: ICMP (`ping_rtt.py`) towards an address behind the
     UPF that answers ping, and HTTP (`http_rtt.py`) towards the Edge ClusterIP;
   - **UDP probe** (1 Mbit/s, role `probe`) on the measured session;
   - **competing load** (15 Mbit/s, role `load`, SL1/SL2/SL3 only) from a Telemetry session;
   - **CPU/RAM** on VM1 and on VM2 (separate streams);
   - **command delays** on VM1 (`commands.py`), which keeps polling 15 s after the end.
3. Check every exit code (0 ok, 1 failure, 2 warning); a failed stream is re-run, never replaced by 0.
   A warning from `commands.py` (incomplete collection or Edge timestamps in whole seconds)
   is reported with the results.

TCP throughput is measured in separate runs, without competing load.
Wait ~10 s between runs; reset the vehicle scenario between runs.

## 8. Run order

| Configuration | Runs |
|---|---|
| V1 baseline | SL0 (2 UE, then 1 UE), then SL1 (needs the bottleneck-only variant) |
| V2 slicing | SL2-NL, then SL2 (needs the bottleneck-only variant) |
| V3 slicing + QoS | SL3-NL, then SL3 |

Configurations are switched through Argo CD between sessions, never during a session.

## 9. Recorded files

| File | Content |
|---|---|
| `qos/results/<run_id>/run.json` | run conditions and explicit start time |
| `qos/results/<run_id>/<stream_id>.csv` | raw measurements (contract format) |
| `qos/results/<run_id>/<stream_id>.meta.json` | protocol, role, source VM, UE, interface, status, error |
| `qos/results/<run_id>/commands.csv` | command events (Edge server timestamps) |
| `qos/analysis/output/` | per-run, per-condition, commands, isolation, rejected tables |
| `qos/graphs/` | final figures |

QoS rules (HTB classes and counters) and offered vs achieved load are noted in `run.json`
(`notes`) and in the iPerf3 load stream.

Local test data is labelled `LOCAL` and is not stored in `qos/results/`.

## 10. Open points

- [ ] Group 1: bottleneck-only variant (10 Mbit/s, single FQ-CoDel queue) for V1 and V2 (section 4)
- [ ] Group 1: an ICMP-reachable address behind the UPF (the Edge ClusterIP does not answer ping)
- [ ] Group 1: iPerf3 servers on the N6 side (ports 5201 and 5202)
- [ ] Group 1: access to VM1 / VM2 or a joint session, and measurement time windows
- [x] Group 1: bottleneck rate and QoS classes (Phase 7: 10 Mbit/s, Safety 4 / Telemetry 6 Mbit/s)
- [x] Group 1: Edge event timestamps with milliseconds (PR #21, #23)
- [x] Member 2: binding of probes to Safety / Telemetry interfaces (source-address routing, PR #13)
