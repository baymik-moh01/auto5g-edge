# Phase 10 — Validation Results

Validation date: December 23, 2026.

| Test | Expected result | Observed result |
|---|---|---|
| Subscriber provisioning | 20 subscribers | PASS |
| 5 UE registration | 5 UEs, 10 PDU sessions | PASS |
| 10 UE registration | 10 UEs, 20 PDU sessions | PASS |
| 20 UE registration | 20 UEs, 40 PDU sessions | PASS |
| Concurrent UDP measurements | Valid result for each UE | PASS |
| Safety ICMP measurements | Results collected | PASS |
| Initial 20 UE stability | No infrastructure failure | FAIL: post-test OOM |
| UPF recovery | Running pod | PASS |
| SMF recovery | Successful PFCP association | PASS |
| Resized SMF retest | 20 UEs, 40 sessions, no new restart | PASS |
| Helm lint | No chart failure | PASS |
| Helm resource comparison | Only SMF resources differ | PASS |
| UE and routing cleanup | No remaining UE or custom routing rule | PASS |

## Evidence

- [Initial measurements](reports/phase-10-assets/evidence/initial-summary.csv)
- [Retest measurements](reports/phase-10-assets/evidence/retest-summary.csv)
- [Resource monitoring](reports/phase-10-assets/evidence/stability-monitor-retest.txt)
- [Final Kubernetes status](reports/phase-10-assets/evidence/final-pods.txt)
- [SMF resource configuration](reports/phase-10-assets/evidence/smf-resources-final.json)
- [Final QoS counters](reports/phase-10-assets/evidence/qos-retest-after.txt)

## Validation boundary

The initial twenty-UE measurements were collected before the
observed SMF OOM. They remain exploratory measurements, but
the initial stability condition failed.

The corrective retest completed successfully within its
limited observation period.

Final GitOps reconciliation must be verified separately
after the configuration is merged.
