# Phase 9 — Final Integration and System Demonstration

## 1. Introduction

Phase 9 concludes the Auto5G Edge implementation
through complete end-to-end integration and functional
validation of the experimental private 5G architecture.

## 2. Infrastructure validation

The Hyper-V infrastructure was restarted successfully.

K3s, free5GC and the Edge application recovered,
with Argo CD reporting both applications as Synced
and Healthy.

The SMF successfully established its PFCP association
with the active UPF.

## 3. End-to-end demonstration

Two simulated autonomous vehicles were connected
through UERANSIM to the private 5G Core.

Four PDU sessions provided separate safety and
telemetry communication paths.

The Python vehicle agents exchanged application data
with the FastAPI Edge service through these sessions.

The live dashboard displayed vehicle movement,
network traffic status, collision warnings and
command execution events.

## 4. Collision avoidance

The Edge application detected a predicted conflict
at the simulated intersection.

CAR-01 received and executed a SLOW_DOWN command,
reducing its speed to 3 m/s.

A subsequent RESUME command restored its nominal
speed of 10 m/s.

Both vehicles reached their intended destinations.

Both generated commands were successfully completed.

## 5. QoS integration

The final V3 configuration classified safety and
telemetry traffic into separate HTB classes.

Safety traffic received higher scheduling priority
within the shared experimental 10 Mbps bottleneck.

Matching classifier and traffic-control counters
confirmed the expected packet classification.

Phase 8 provides the complementary quantitative
evaluation of performance isolation under congestion.

## 6. Dashboard resilience

Disconnecting CAR-01 caused its dashboard state
to become STALE.

CAR-02 remained connected, and the Edge application
continued operating normally.

Historical commands and the last known vehicle
position remained available.

## 7. Limitations

The system uses simulated radio access and vehicles
within a controlled virtualized environment.

The demonstration does not represent certified
automotive collision avoidance, physical radio
performance or production-scale capacity.

## 8. Conclusion

The final integration successfully demonstrates
the combination of private 5G, Kubernetes,
GitOps, network slicing, QoS enforcement,
Edge computing and real-time visualization.

The functional objectives of Phase 9 were achieved.

## 9. References

- [Final architecture](../architecture/phase-9-final-integration.md)
- [Reproduction guide](../phase-9-reproduction-guide.md)
- [Validation results](../phase-9-validation-results.md)
- [Phase 8 performance report](phase-8-report.md)

## 10. Final demonstration evidence

### Live vehicle visualization

![Live dashboard](phase-9-assets/screenshots/01-live-dashboard.png)

Figure 1 — Live visualization of connected vehicles.

### Collision risk detection

![Collision warning](phase-9-assets/screenshots/02-collision-warning.png)

Figure 2 — Collision prediction and SLOW_DOWN command.

### Safety command completion

![Resume completed](phase-9-assets/screenshots/03-resume-completed.png)

Figure 3 — Successful execution of the RESUME command.

### Disconnected vehicle detection

![Stale vehicle](phase-9-assets/screenshots/04-stale-vehicle.png)

Figure 4 — CAR-01 marked as STALE while CAR-02
remains connected.
