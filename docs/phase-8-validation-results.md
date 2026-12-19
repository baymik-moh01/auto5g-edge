# Phase 8 — Experimental Validation Results

## Validation Summary

Validation date: 19 December 2026.

Tested Git revision:

9d4af4959de3627c405c089070eb43267b5d50c3

| Validation area | Status |
|---|---|
| Hyper-V infrastructure | PASS |
| 5G registration and PDU sessions | PASS |
| V1 shared bottleneck | PASS |
| V2 logical slicing | PASS |
| V3 differentiated QoS | PASS |
| Main QoS experiments | 21/21 |
| Dedicated TCP experiments | 9/9 |
| Rejected measurement streams | 0 |
| Final statistical analysis | PASS |
| Final graph generation | 8/8 |
| Final Argo CD applications | Synced / Healthy |

## Quantitative Results

| Metric under congestion | V1 | V2 | V3 |
|---|---:|---:|---:|
| HTTP RTT p95 (ms) | 1294.626 | 1174.413 | 3.318 |
| ICMP RTT p95 (ms) | 1553.000 | 1549.450 | 1.058 |
| UDP throughput (Mbps) | 0.601 | 0.600 | 1.000 |
| UDP loss (%) | 41.163 | 41.297 | 0 |
| UDP jitter (ms) | 4.234 | 4.258 | 0.274 |
| Command delivery (%) | 90.9 | 70.8 | 100 |
| Command deadline success (%) | 54.5 | 50.0 | 100 |
| Mean command ACK (ms) | 1032.3 | 768.1 | 72.3 |

## No-Load TCP Validation

| Configuration | R1 | R2 | R3 | Mean (Mbps) |
|---|---:|---:|---:|---:|
| V1 | 9.471 | 9.471 | 9.472 | 9.471 |
| V2 | 9.472 | 9.472 | 9.472 | 9.472 |
| V3 | 9.471 | 9.471 | 9.471 | 9.471 |

## Acceptance and Interpretation

V3 preserves safety UDP throughput and eliminates observed safety
probe loss across the three loaded repetitions.

HTTP and ICMP remain close to their respective no-load reference
conditions.

The number-of-objects comparison is validated for one and two UEs,
but the maximum supported UE count has not been established.

Command results use generated-command denominators. Zero-command
runs do not represent successful or unsuccessful command deliveries.

The experimental validation is accepted within the scope and
limitations described in the Phase 8 report.

## Evidence

See the [Phase 8 report](reports/phase-8-report.md) and its
associated statistical tables and figures.
