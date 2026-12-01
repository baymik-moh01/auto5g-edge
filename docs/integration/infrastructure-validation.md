# Infrastructure Validation Report

Date: 2026-12-01

## Environment

- Host: Windows 11
- CPU: Intel Core i7-11850H, 8 cores / 16 logical processors
- Host RAM: 32 GB
- VirtualBox: 7.2.0

| VM | RAM | Host-only IP |
|---|---|---|
| 5g-core | 12 GB | 192.168.56.10 |
| 5g-ran | 3 GB | 192.168.56.20 |

## Validation results

| Test | Result |
|---|---|
| K3s node readiness | PASS |
| CoreDNS readiness | PASS |
| Metrics Server readiness | PASS |
| External DNS resolution | PASS |
| HTTPS connectivity from Pod | HTTP 200 |
| RAN VM to Kubernetes network | PASS |
| Bidirectional UDP communication | PASS |
| Pod source IP preservation | PASS |
| Pod source port preservation | PASS |
| gtp5g module loading | PASS |
| SCTP module loading | PASS |
| K3s clean shutdown | PASS - 14.07 seconds |
| K3s startup | PASS - 6.11 seconds |

## Final UDP regression test

Source Pod IP: 10.42.0.10

Destination: 192.168.56.20:2152

Observed source: 10.42.0.10:2154

The original source address and port were preserved.

## Baseline resource usage

- CPU: 223m (5%)
- Memory: 1023 MiB (8%)

## Remaining validation

- Automatic networking service activation after the
  corrected systemd dependency configuration.
- Actual SCTP/NGAP communication.
- Actual GTP-U communication.
- UE registration and PDU session establishment.

## Conclusion

The infrastructure is ready for initial free5GC deployment
and protocol-level integration testing.
