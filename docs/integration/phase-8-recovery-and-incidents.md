# Phase 8 — Infrastructure Incidents and Recovery

## INC-01 — Virtualization Stability

### Observation

Earlier experiments on VirtualBox encountered recurring kernel
stability and timing issues that affected confidence in performance
measurements.

### Recovery

The experimental infrastructure was migrated to Microsoft Hyper-V.

The existing VirtualBox virtual machines and disk images were
preserved as a recovery option.

### Status

Recovered for the final experimental campaign.

## INC-02 — Clock Synchronization

### Observation

A clock discrepancy of approximately eleven minutes was observed
between the Core and RAN virtual machines.

This discrepancy made coordinated measurement windows unreliable.

### Recovery

The RAN time synchronization service was restarted and the
clocks were compared again.

Clock consistency checks were integrated into the batch procedure.

### Status

Recovered.

## INC-03 — Interrupted Measurement Attempt

### Observation

An initial SL0 repetition produced incomplete resource monitoring,
failed measurements and an invalid observation window.

The logs are consistent with an execution or timing interruption.
The exact underlying cause was not conclusively established.

### Recovery

- The failed attempt was excluded from the accepted dataset.
- Its files were preserved separately.
- Wall-clock and monotonic-clock monitoring were introduced.
- The repetition was executed again.
- Subsequent measurement streams were verified.

### Status

Recovered. The unsuccessful attempt is excluded from the 30
accepted experiments.

## INC-04 — SMF Association With an Obsolete UPF

### Observation

Following configuration changes, the SMF occasionally established
its PFCP association with the previous UPF pod while that pod was
being terminated.

### Recovery

The previous UPF pod was allowed to terminate. The SMF deployment
was restarted, and its PFCP association was verified against the
new UPF pod address.

### Status

Operational recovery validated.

## INC-05 — iPerf3 Server Binding

### Observation

The initial iPerf3 instance on port 5201 experienced connection
and measurement failures. An additional server explicitly bound
to the lab IP on port 5202 operated successfully.

### Recovery

The system iPerf3 service was stopped and both measurement
servers were explicitly bound to 192.168.56.10 on their
dedicated ports.

UDP and TCP measurements subsequently completed successfully.

### Status

Recovered.

## INC-06 — Fair Bottleneck Configuration

### Observation

The original V1 and V2 configurations did not enforce the same
controlled bottleneck as V3.

Comparing the original configurations under load would therefore
confound the impact of QoS with differences in available bandwidth.

### Recovery

PR #26 introduced a shared 10 Mbps bottleneck-only overlay for
V1 and V2.

The common bottleneck was verified at runtime, while V3 retained
the differentiated Safety and Telemetry HTB classes.

### Status

Resolved.

## Final Infrastructure Status

The final campaign contains 30 completed experiments, with no
rejected measurement streams in the final analysis.

No matching kernel lockup or stall incidents were reported by
the available per-run kernel checks during the accepted batches.

The final V3 configuration remains deployed, with both Argo CD
applications observed as Synced and Healthy.

The earlier unsuccessful attempts remain outside the accepted
experimental dataset.

Validation date: 19 December 2026.
