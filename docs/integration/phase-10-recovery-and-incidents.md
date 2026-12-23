# Phase 10 — Recovery and Incidents

## INC-10-01 — SMF memory cgroup OOM

Date: December 23, 2026.

### Observations

The initial twenty-UE test ended at 12:35:30 UTC.

At 12:35:32 UTC, the kernel reported:

    Memory cgroup out of memory: Killed process 13091 (smf)

The SMF container had a memory limit of 256 MiB and
a CPU limit of 200 millicores.

Charging report warnings and duplicate PFCP transaction
sequence numbers were also observed.

### Corrective action

- Increased SMF memory request to 512 MiB.
- Increased SMF memory limit to 1 GiB.
- Increased SMF CPU request to 250 millicores.
- Increased SMF CPU limit to one CPU.

### Validation

The sixty-second twenty-UE retest completed with no
additional observed OOM or SMF restart.

Status: mitigated in the tested condition.

Long-term behavior and the charging/PFCP warnings
remain subjects for further investigation.

## INC-10-02 — UPF CrashLoopBackOff

The UPF could not restart successfully and reported:

    UPF Cli Run Error: open Gtp5g: open link: create: file exists

The failure is consistent with an existing GTP interface
in the pod network namespace.

The initial trigger of the UPF restart was not established.

### Recovery

- Stopped experimental UEs.
- Recreated the UPF pod.
- Redeployed the SMF with increased resources.
- Verified the PFCP association with the replacement UPF.
- Re-established forty PDU sessions.

Status: recovered.

## INC-10-03 — Delayed PDU readiness

During retest preparation, the final UEs had not yet
established their sessions when routing configuration began.

The benchmark exited before generating measurement traffic.

All forty PDU interfaces subsequently became available,
and the benchmark was relaunched successfully.

Preventive action: verify registration and PDU readiness
before launching measurement traffic.

## INC-10-04 — Argo CD comparison status

Argo CD reported Unknown synchronization status during
the recovery period, while the applications remained Healthy.

GitOps reconciliation must be confirmed independently
before declaring synchronization recovered.

## Evidence

- [UPF error](../reports/phase-10-assets/evidence/upf-incident.txt)
- [SMF warnings](../reports/phase-10-assets/evidence/smf-incident.txt)
- [Retest monitoring](../reports/phase-10-assets/evidence/stability-monitor-retest.txt)
