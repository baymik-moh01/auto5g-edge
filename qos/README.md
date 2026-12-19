# QoS measurement tools — Member 4

Measure the QoS of the Auto5G Edge lab (RTT, throughput, jitter, loss, CPU/RAM, command delays)
and analyse the results.

- Rules (scenarios, metrics, CSV format): [`contracts/qos-protocol.md`](../contracts/qos-protocol.md)
- Run procedure: [`protocol.md`](protocol.md)

## Design

One **run** = one folder `qos/results/<run_id>/`:

| File | Content |
|---|---|
| `run.json` | run conditions, written once by `start_run.py`: scenario, Git revision, repetition, UE count, load, **explicit start time**, duration, warm-up |
| `<stream_id>.csv` | one file per measurement stream, **unchanged contract CSV format** |
| `<stream_id>.meta.json` | stream identity: protocol (icmp/udp/tcp/host/http), role (probe/load/monitor/commands), source VM, UE, interface, status, error |
| `commands.csv` | command events, contract format (Edge server timestamps) |

Every tool reads `run.json`, so all streams of a run share the same conditions, Git revision
and start time. The analysis never averages different protocols, roles, VMs, UEs or slices.

## Folder layout

| Path | Content |
|---|---|
| `scripts/start_run.py` | create a run folder and `run.json` |
| `scripts/ping_rtt.py` | ICMP RTT samples + ICMP loss after warm-up |
| `scripts/http_rtt.py` | HTTP (application) RTT samples to the Edge + request failure rate after warm-up |
| `scripts/iperf_test.py` | TCP or UDP throughput, UDP jitter / loss (warm-up omitted with `iperf3 -O`) |
| `scripts/resources.py` | CPU / RAM of one VM |
| `scripts/commands.py` | command receipt / completion delays from `GET /events` |
| `scripts/common.py` | shared helpers |
| `analysis/analyse.py` | per-run and per-condition statistics, command rates, isolation index |
| `tests/test_qos.py` | regression tests (synthetic data, no 5G needed) |

## Requirements

```bash
sudo apt install iputils-ping iperf3 python3-pandas python3-matplotlib
```

Measurement scripts use only the Python standard library; `analyse.py` needs pandas.

## Running one run

```bash
# 1. Create the run (start in 20 s)
python3 qos/scripts/start_run.py --run-id SL1-2UE-30M-R1 --scenario SL1 \
  --git-revision <deployed_rev> --repetition 1 --ue-count 2 --load-mbps 30

# UE interfaces are named car01tun<N> / car02tun<N> (UERANSIM tunName prefix); the slice is
# given by the address pool (10.61.0.0/16 Telemetry, 10.60.0.0/16 Safety). Use the Member 2
# discovery script ueransim/scripts/discover_sessions.py (see ueransim/README.md) or
# `ip -br -4 addr | grep tun` to get the interface and address of each session.

# 2. Within 20 s, start every tool of the run (they wait for the common start time)
D=qos/results/SL1-2UE-30M-R1
python3 qos/scripts/ping_rtt.py   --run-dir $D --target <edge_n6_ip> --interface car01tun0 \
  --slice baseline --source-vm vm2 --ue-id car01
python3 qos/scripts/http_rtt.py   --run-dir $D --url http://<edge_clusterip>:8000 --bind <car01_ip> \
  --slice baseline --source-vm vm2 --ue-id car01
python3 qos/scripts/iperf_test.py --run-dir $D --server <iperf_n6_ip> --port 5201 --bind <car01_ip> \
  --mode udp --bitrate 1M --role probe --slice baseline --source-vm vm2 --ue-id car01
python3 qos/scripts/iperf_test.py --run-dir $D --server <iperf_n6_ip> --port 5202 --bind <car02_ip> \
  --mode udp --bitrate 30M --role load --slice baseline --source-vm vm2 --ue-id car02
python3 qos/scripts/resources.py  --run-dir $D --source-vm vm2
```

If the UEs run in network namespaces (`useNamespace: true` in the UERANSIM configs; currently
`false`), start the VM2 tools inside the UE namespace: `sudo ip netns exec <namespace> python3 ...`.

ICMP or HTTP RTT: the Edge is exposed through a Kubernetes ClusterIP (phase 6:
`http://10.43.250.218:8000`), which usually does not answer ping. `http_rtt.py` measures the
application round trip of a small `GET` (default `/vehicles`) on a keep-alive connection bound to
the UE address, like the vehicle agents (network + Edge processing). ICMP and HTTP RTT are
separate streams (`protocol` = `icmp` / `http`) and are never merged; the report must state which
one is shown.

`http_rtt.py` rules:
- `--bind` (UE address) is **mandatory with `--source-vm vm2`**, so no request can leave through
  the management network; it stays optional for local tests;
- the TCP connection is (re)opened **before** the timer starts: the RTT never includes TCP
  connection setup, and reconnections are counted (`connections` in the `.meta.json`);
- each request has one **send time**, used both as the `rtt_ms` timestamp and for the failure
  rate, so the warm-up is removed identically from both;
- invalid URL, port, path, interval or timeout, or no request sent after the warm-up: `failed`,
  exit code 1.

On VM1 (same `run.json` copied there): `resources.py --source-vm vm1` and
`commands.py --edge-url <edge_url> --source-vm vm1`. Copy the produced files back into the same run folder.

Every script exits with a **non-zero code** when the measurement fails (including an iPerf3
process that exits with an error while printing readable JSON); values are then left
empty and the `.meta.json` status is `failed` with the reason.

`commands.py` checks that event collection is complete: the API keeps only the last 100 events,
so consecutive full responses must overlap and already-seen events must not disappear (Edge
restart). Otherwise the stream status is `incomplete`, the reasons are listed, the exit code is
**2**, and the analysis reports the command statistics as `INCOMPLETE`.

`commands.py` also records the resolution of the Edge timestamps (`timestamp_resolution`).
If the Edge writes whole seconds (`2026-12-15T10:00:05Z`), a 150 ms delay can appear as 0 or
1000 ms: the script exits with code **2**, the per-run command delays are excluded, and the
analysis reports `LOW_RESOLUTION 1 s` and leaves the 1000 ms deadline success empty (N/A).
The Edge should write milliseconds (`2026-12-15T10:00:05.123Z`).

Exit codes: 0 = reliable measurement, 1 = failure, 2 = completed with a warning. A real 100 % packet loss is a
valid measurement (status `ok`); a missing interface or an unreachable server is a failure.

## Analysis

```bash
python3 qos/analysis/analyse.py --results-dir qos/results --out-dir qos/analysis/output \
  --graph qos/graphs/rtt_p95.png
```

| Output | Content |
|---|---|
| `per_run.csv` | n, missing, mean, p95, max per run and stream |
| `per_condition.csv` | repetitions pooled: repetition count, samples, mean, p95 (raw samples), std between runs |
| `commands.csv` | generated, delivery rate, receipt deadline success (≤ 1000 ms), mean delays, `reliability` (complete / INCOMPLETE / LOW_RESOLUTION) |
| `isolation.csv` | critical probe p95 RTT under load / without load (SL1/SL0, SL2/SL2-NL, SL3/SL3-NL): **one index per offered load and per probe identity** (Git revision, UE count, UE, source VM, protocol, slice must match the no-load reference); N/A otherwise |
| `rejected.csv` | failed streams and runs with inconsistent run / scenario / Git revision |

Warm-up: RTT / CPU / RAM samples outside `[start + warmup, start + duration]` are removed using the
start time in `run.json`; iPerf3 omits the warm-up itself (`-O`); ICMP loss and command delays are
computed only for packets / commands sent or created after the warm-up.

## Tests (no 5G needed)

```bash
python3 -m unittest discover -s qos/tests -v
```

54 regression tests: warm-up exclusion, VM / protocol / role separation, Git revision
consistency, failure handling (missing interface, unreachable server, invalid iPerf3 JSON,
iPerf3 non-zero exit code), repetition count, isolation index per offered load and probe
identity, command rates, event collection completeness (API gaps, history reset),
Edge `/events` with a mock server, environment proxies ignored, Edge timestamps
without milliseconds, HTTP RTT probe (missing UE address, `--bind` required on VM2, unreachable Edge, HTTP errors,
send-time timestamps, TCP setup excluded, invalid parameters, no request in the window,
ICMP / HTTP separation).

Local trial: run `start_run.py` with `--results-dir /tmp/qos-local --scenario LOCAL`, local
`iperf3 -s -p 5201` / `-p 5202` servers, `--target 127.0.0.1`, `--source-vm local`.
Local or synthetic results are never stored in `qos/results/`.

## Limitations

- Results describe the virtual lab only: UERANSIM does not model radio scheduling, no URLLC claim.
- VM1 and VM2 clocks are not guaranteed to be synchronised: check `timedatectl` before a session.
  Command delays use the Edge server clock only; `commands.py` must run on the Edge VM.
- VirtualBox soft lockups can create latency spikes; CPU/RAM is recorded per VM to identify them.
