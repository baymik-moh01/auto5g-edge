# Auto5G Edge — Infrastructure Incident Report

## 1. Executive summary

During Phase 4 deployment and validation, the virtualized
infrastructure experienced intermittent CPU scheduling
and timing anomalies.

These anomalies affected Linux kernel responsiveness,
the container runtime and Kubernetes control plane.

The free5GC deployment remains operational during
responsive periods, but continuous infrastructure
stability has not been established.

| Parameter | Value |
|---|---|
| Incident ID | INFRA-001 |
| Date | December 5, 2026 |
| Environment | VM1 - 5g-core |
| Severity | High infrastructure impact |
| Status | Unresolved |
| Functional deployment | Conditionally accepted |
| QoS benchmarking | Deferred |

## 2. Environment

| Component | Configuration |
|---|---|
| Host OS | Windows 11 |
| Processor | Intel Core i7-11850H |
| Logical host CPUs | 16 |
| Host RAM | 32 GiB |
| VirtualBox | 7.2.0 |
| Windows hypervisor | Active |
| VirtualBox execution backend | NEM |
| VM1 operating system | Ubuntu 24.04.3 LTS |
| Linux kernel | 6.8.0-151-generic |
| VM1 CPU allocation | 4 vCPUs |
| VM1 RAM allocation | 12 GiB |
| Kubernetes | K3s v1.34.13+k3s1 |
| Container runtime | containerd 2.2.10-k3s1 |

VM2 remained switched off during the final
Phase 4 investigation.

## 3. Observed symptoms

The following symptoms were observed:

- Repeated Linux kernel soft lockups.
- RCU stalls.
- Clocksource long readout intervals.
- Systemd watchdog failures.
- Kubernetes API request timeouts.
- HTTP/2 connection interruptions.
- Container runtime ExecSync timeouts.
- Kine datastore communication failures.
- Intermittent NodeNotReady events.
- Readiness and liveness probe failures.
- Metrics-server instability.
- Kubernetes port-forward interruptions.

These symptoms occurred across multiple namespaces
and were not isolated to a single free5GC component.

## 4. Incident timeline

All timestamps are UTC on December 5, 2026.

| Time | Observation |
|---|---|
| 09:54 | Early kernel soft lockup before core deployment |
| 12:45 | Kubernetes API and container runtime timeouts |
| 12:48 | Kernel CPU soft lockup |
| 12:49 | Additional kernel soft lockup |
| 17:29:19 | Major kernel timing and watchdog anomaly |
| 17:38:01 | Soft lockups affecting all four vCPUs |
| 17:59:26 | Multiple container runtime processes affected |
| 18:00:26 | Simultaneous soft lockups on four vCPUs |
| 18:00:27 | API and Kine communication failures |
| 18:04:56 | Node NotReady: container runtime is down |
| 18:05:26 | Node returns to Ready |
| 18:12:56 | Further kernel soft lockup |

The observed recovery did not permanently resolve
the infrastructure instability.

## 5. Kernel evidence

Kernel logs reported repeated soft lockup durations
between approximately 22 and 29 seconds.

A particularly large reported duration of 7476 seconds
was recorded on CPU0 and CPU1 at 17:29:19.

The same event included:

- RCU stall warnings.
- Clocksource long readout interval.
- systemd-networkd watchdog failure.
- systemd-timesyncd watchdog failure.
- systemd-journald watchdog failure.

Because clocksource anomalies were present, the
reported lockup duration cannot be interpreted
as a verified continuous downtime interval.

## 6. Kubernetes and runtime impact

The Kubernetes logs showed:

- API handler timeouts.
- Failed API watch connections.
- ExecSync deadline exceeded errors.
- Kine keepalive acknowledgement timeouts.
- Temporary loss of container runtime responsiveness.

The node reported NotReady at 18:04:56 with:

Reason: KubeletNotReady

Message: container runtime is down

The node returned to Ready at 18:05:26.

This represents a 30-second interval between the
recorded readiness transitions, not a measurement
of the entire application outage.

## 7. Resource consumption investigation

Final resource measurements collected at approximately
18:06 UTC showed:

| Metric | Observed value |
|---|---|
| Allocated CPU | 4 vCPUs |
| Node CPU usage | 808m |
| Node CPU utilization | 20 percent |
| Node memory usage | 2159 MiB |
| Available VM memory | 9.7 GiB |
| Available disk space | 81 GiB |
| Root filesystem utilization | 14 percent |
| Swap activity | None |
| CPU pressure avg10 | 31.94 percent |
| Memory pressure avg10 | 0.00 percent |
| I/O pressure avg10 | 0.01 percent |

System load averages:

| Interval | Load average |
|---|---:|
| 1 minute | 7.94 |
| 5 minutes | 17.95 |
| 15 minutes | 29.94 |

Kubernetes node conditions:

- Ready: True.
- MemoryPressure: False.
- DiskPressure: False.
- PIDPressure: False.

The observed measurements do not indicate memory
exhaustion or disk exhaustion.

High CPU pressure despite relatively low measured
CPU utilization suggests scheduling contention
or timing anomalies.

## 8. Additional vmstat investigation

A subsequent vmstat sample contained the following
notable consecutive observations:

| Metric | Observation 1 | Observation 2 |
|---|---:|---:|
| Runnable tasks | 97 | 1 |
| CPU idle | 98 percent | 19 percent |
| Blocked tasks | 0 | 0 |
| I/O wait | 0 percent | 0 percent |
| Reported CPU steal | 0 percent | 0 percent |

Most other intervals reported substantial idle CPU
capacity and between 2 and 9 runnable tasks.

The runnable task count is instantaneous, whereas
CPU utilization is measured over a sampling interval.

This observation is consistent with sudden task
activity, scheduling delays or timing anomalies.

It does not independently prove a hypervisor fault.

Zero reported steal time does not exclude
virtualization scheduling problems.

## 9. Hypervisor investigation

The earlier VirtualBox host investigation identified:

- Windows hypervisor active.
- Virtualization-based security active.
- VirtualBox NEM execution backend.
- VT-x unavailable to the native VirtualBox backend.
- VirtualBox timing catch-up warnings.
- Snail execution mode reported by VirtualBox.

The Linux guest identified its virtualization
environment as oracle and reported a KVM
paravirtualization vendor.

The KVM vendor reported inside the guest does not
mean that the physical Windows host runs KVM.

The leading hypothesis is that the interaction
between the Windows hypervisor and VirtualBox NEM
contributes to the observed guest timing and
scheduling instability.

No controlled comparison with an alternative
hypervisor configuration was performed.

The definitive root cause remains unconfirmed.

## 10. Impact assessment

| Component | Observed impact |
|---|---|
| Linux kernel | Soft lockups and timing anomalies |
| Container runtime | Temporary responsiveness failures |
| Kubernetes API | Timeouts and watch interruptions |
| Kubernetes node | Temporary NotReady transitions |
| Argo CD | Interrupted API communication |
| free5GC | Intermittent probe failures |
| MongoDB | Temporary probe timeouts |
| Metrics-server | Repeated restarts |
| WebUI access | Port-forward interruptions |

At the 17:44 health snapshot:

- All 22 Kubernetes pods were Ready.
- All 12 free5GC pods were Ready.
- All seven Argo CD pods were Ready.
- AUSF had one recorded restart.
- WebUI had one recorded restart.
- Metrics-server had 18 cumulative restarts.
- MongoDB had zero restarts.

These are cumulative restart counters at that
specific observation time.

They do not establish that every restart was
caused by the same incident.

## 11. Recovery and mitigation

The infrastructure recovered responsiveness
without requiring changes to the Windows
virtualization configuration.

A direct SSH tunnel to the WebUI ClusterIP
was used as an alternative to the unstable
Kubernetes port-forward connection.

The successful access path was:

Windows browser
    -> Local SSH tunnel
    -> VM1 SSH server
    -> WebUI ClusterIP service

This workaround restores an administrative access
path but does not resolve the underlying incident.

No additional pod restarts were intentionally
introduced during the final investigation.

## 12. Post-recovery verification

The following results were observed during
final Phase 4 validation:

| Verification | Result |
|---|---|
| Kubernetes pods | 22/22 Ready |
| free5GC pods | 12/12 Ready |
| Argo CD pods | 7/7 Ready |
| Managed GitOps resources | 57/57 Synced |
| NRF registration inventory | 9 unique profiles |
| MongoDB connectivity | Successful |
| MongoDB PVC | Bound |
| Subscriber inventory | 2 subscribers |
| AMF SCTP endpoint | Verified |
| SMF PFCP socket | Verified |
| UPF PFCP and GTP-U sockets | Verified |

These are point-in-time observations.

Continuous availability and current PFCP
association health after every interruption
have not been established.

## 13. Decision

The project team decided to preserve the existing:

- Windows configuration.
- Windows hypervisor configuration.
- VirtualBox configuration.
- VM CPU and memory allocations.
- Kubernetes configuration.
- free5GC deployment.

Increasing the allocated vCPU count was considered,
but insufficient evidence exists that CPU capacity
is the primary problem.

VM1 remains configured with four vCPUs
and 12 GiB of allocated RAM.

No permanent infrastructure fix is claimed.

## 14. Integration precautions

Before runtime integration:

- Verify Kubernetes API responsiveness.
- Verify node and free5GC readiness.
- Verify NRF registration consistency.
- Verify MongoDB connectivity.
- Verify current AMF and UPF endpoints.
- Verify current SMF-UPF PFCP communication.
- Confirm that no active infrastructure
  interruption prevents functional testing.

During integration:

- Record unexpected infrastructure interruptions.
- Distinguish application errors from infrastructure errors.
- Avoid drawing conclusions from interrupted tests.
- Repeat invalidated functional tests when responsive.

## 15. QoS measurement limitations

The following measurements cannot currently
be considered reliable performance benchmarks:

- End-to-end latency.
- Latency percentiles.
- Jitter.
- Packet loss.
- Throughput.
- Deadline success rate.
- Slice performance isolation.

Virtual CPU scheduling stalls and timing anomalies
may distort these measurements.

Reliable QoS benchmarking must be performed
under sufficiently stable infrastructure conditions.

## 16. Conclusion

The free5GC baseline deployment and GitOps
implementation have been functionally validated
within the completed Phase 4 scope.

The infrastructure incident remains unresolved.

Phase 4 is conditionally accepted for further
functional integration.

The project does not claim continuous availability,
production readiness or validated QoS performance.

The incident must remain documented until its
root cause and resolution are established.
