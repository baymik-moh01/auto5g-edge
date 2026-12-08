# QoS measurement tools — Member 4

Tools used to measure the QoS of the Auto5G Edge lab (RTT, throughput, jitter, loss, CPU/RAM)
and to analyse the results.

- Rules (scenarios, metrics, CSV format): [`contracts/qos-protocol.md`](../contracts/qos-protocol.md)
- Run procedure: [`protocol.md`](protocol.md)

## Folder layout

| Path | Content |
|---|---|
| `scripts/ping_rtt.py` | RTT with ping, one CSV row per sample |
| `scripts/iperf_test.py` | TCP throughput, UDP throughput / jitter / loss (iPerf3) |
| `scripts/resources.py` | CPU and RAM of the machine, one sample per second |
| `analysis/analyse.py` | warm-up exclusion, count / mean / p95 / max, RTT graph |
| `results/` | raw CSV files of real 5G runs |
| `graphs/` | final figures |

## Requirements

```bash
sudo apt install iputils-ping iperf3 python3-pandas python3-matplotlib
```

`ping_rtt.py`, `iperf_test.py` and `resources.py` use only the Python standard library.

## Common options

All measurement scripts write to the contract CSV format and accept:

| Option | Meaning |
|---|---|
| `--run-id` | run name, e.g. `SL1-2UE-30M-R3` (required) |
| `--scenario` | `LOCAL`, `SL0`, `SL1`, `SL2`, `SL2-NL`, `SL3`, `SL3-NL` (required) |
| `--git-revision` | deployed Git revision |
| `--ue-count` | number of UEs |
| `--slice` | `baseline`, `safety` or `telemetry` |
| `--load-mbps` | competing load of the scenario |
| `--output` | CSV file (rows are appended) |

A failed measurement is written as an empty value, never as 0.

## Usage

**RTT** — 600 pings, one every 200 ms (120 s), through a UE interface:

```bash
python3 qos/scripts/ping_rtt.py --target <edge_n6_ip> --interface uesimtun0 \
  --count 600 --interval 0.2 --run-id SL0-2UE-0M-R1 --scenario SL0 \
  --ue-count 2 --slice baseline --output qos/results/results.csv
```

**UDP probe** — 1 Mbit/s for 120 s, bound to the UE address, server port 5201:

```bash
python3 qos/scripts/iperf_test.py --mode udp --bitrate 1M --duration 120 \
  --server <iperf_n6_ip> --port 5201 --bind <ue_ip> \
  --run-id SL0-2UE-0M-R1 --scenario SL0 --ue-count 2 --output qos/results/results.csv
```

**Competing load** — second iPerf3 flow on another port (e.g. 5202), same run id, `--load-mbps` set.

**TCP throughput** — `--mode tcp` (separate runs, no competing load).

**CPU/RAM** — on each VM, during the run:

```bash
python3 qos/scripts/resources.py --duration 120 --run-id SL0-2UE-0M-R1 \
  --scenario SL0 --output qos/results/resources-vm1.csv
```

**Analysis** — warm-up of 30 s removed from RTT / CPU / RAM samples:

```bash
python3 qos/analysis/analyse.py qos/results/results.csv qos/results/resources-vm1.csv \
  --warmup 30 --summary qos/results/summary.csv --graph qos/graphs/rtt_par_essai.png
```

## Local test (no 5G needed)

```bash
iperf3 -s -p 5201 &          # local iPerf3 server
python3 qos/scripts/ping_rtt.py --run-id LOCAL-1 --scenario LOCAL --count 20 --output /tmp/test.csv
python3 qos/scripts/iperf_test.py --mode udp --run-id LOCAL-1 --scenario LOCAL --duration 5 --output /tmp/test.csv
python3 qos/scripts/resources.py --run-id LOCAL-1 --scenario LOCAL --duration 10 --output /tmp/test.csv
python3 qos/analysis/analyse.py /tmp/test.csv --warmup 0 --summary /tmp/summary.csv --graph /tmp/rtt.png
```

Local results are labelled `LOCAL` and must not be stored in `qos/results/`.

## Limitations

- Results describe the virtual lab only: UERANSIM does not model radio scheduling, no URLLC claim.
- VirtualBox soft lockups can create latency spikes; CPU/RAM is recorded to identify them.
- Command delays (`command_ack_ms`, `command_complete_ms`) need the Edge API (`GET /events`): not implemented yet.
