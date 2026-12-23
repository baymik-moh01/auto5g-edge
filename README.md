# Auto5G Edge

Cloud-native private 5G network for connected vehicles,
combining Network Slicing, QoS, Edge Computing and DevOps.

## Objectives

- Deploy a private 5G Core on Kubernetes.
- Implement Safety and Telemetry network slices.
- Simulate connected vehicles using UERANSIM and Python.
- Develop an intelligent Edge application with FastAPI.
- Visualize vehicle behaviour through a 2D dashboard.
- Evaluate network performance and QoS isolation.
- Automate deployments using GitHub Actions and Argo CD.

## Technologies

- free5GC
- UERANSIM
- Kubernetes (K3s)
- Helm
- GitHub Actions
- Argo CD
- Python
- FastAPI
- HTML, CSS, JavaScript
- iPerf3
- Linux Traffic Control

## Team Responsibilities

| Team | Responsibility |
|---|---|
| Group 1 | Infrastructure, 5G Core, Slicing, QoS, DevOps and Edge |
| Member 2 | UERANSIM and Python vehicle simulation |
| Member 3 | 2D dashboard and application testing |
| Member 4 | QoS testing and performance analysis |

## Infrastructure

- VM1: Ubuntu Server, 12 GB RAM
- VM2: Ubuntu Server, 3 GB RAM
- CI/CD: GitHub-hosted runners

## Integration

All contributors must follow the specifications
defined in the contracts/ directory.

## Collaboration

Development is performed on feature branches.
Changes are reviewed through pull requests.
The main branch contains approved configurations.

## Final Project Status

The complete Auto5G Edge architecture was functionally
validated on December 20, 2026.

### Implemented capabilities

- Kubernetes-based private 5G Core.
- GitOps deployment through Argo CD.
- Two independent network slices per vehicle.
- Differentiated QoS enforcement.
- Python-based autonomous vehicle simulation.
- Edge-based collision risk detection.
- Safety command execution and acknowledgements.
- Live dashboard and stale-data detection.

### Experimental validation

- 21 main experimental runs.
- 9 dedicated TCP throughput experiments.
- Three repetitions per tested condition.
- Controlled 10 Mbps experimental bottleneck.
- Final end-to-end two-vehicle demonstration.

The results apply to the controlled laboratory environment
and do not establish production automotive safety
certification or universal URLLC guarantees.

### Final demonstration

![Auto5G Edge demonstration](docs/reports/phase-9-assets/screenshots/02-collision-warning.png)

## Documentation

- [Complete documentation](docs/README.md)
- [Final system architecture](docs/architecture/phase-9-final-integration.md)
- [Performance evaluation](docs/reports/phase-8-report.md)
- [Final integration report](docs/reports/phase-9-report.md)
- [Final validation results](docs/phase-9-validation-results.md)
- [Reproduction guide](docs/phase-9-reproduction-guide.md)
- [Project closure](docs/phase-9-closure.md)

## Phase 10 — Scalability Extension

An additional scalability campaign was performed on December 23, 2026.

- Up to 20 simulated UEs and 40 PDU sessions.
- Nominal offered Telemetry load up to 20 Mbit/s.
- Identification of an SMF memory resource limitation.
- SMF resource resizing and UPF recovery.
- Successful sixty-second twenty-UE stability retest.

The results are limited to the tested virtualized environment
and do not establish maximum capacity or long-term stability.

See the [Phase 10 technical report](docs/reports/phase-10-report.md).
