# Auto5G Edge — Phase 6 Academic Report

## Edge Computing, Autonomous Vehicle Simulation and GitOps Integration

**Project:** Private 5G Network for Autonomous Vehicles

**Institution:** National School of Applied Sciences of Marrakech

**Specialization:** Networks, Systems and Programmable Services

**Academic year:** 2026–2027

**Validation date:** 17 December 2026

**Status:** Technically validated — repository integration pending

---

## 1. Introduction

The previous phases of the Auto5G Edge project established
a functional private 5G Standalone infrastructure based
on free5GC, Kubernetes and UERANSIM.

Phase 5 validated the integration of the simulated Radio
Access Network with the 5G Core and demonstrated successful
UE registration and PDU session establishment.

Phase 6 extends this infrastructure with a practical
application involving simulated autonomous vehicles
and an Edge computing service.

The objective is to demonstrate that a private 5G network
can transport application traffic between simulated
vehicles and a centralized Edge service responsible
for monitoring vehicle state and coordinating an
academic collision avoidance scenario.

This phase also introduces a complete container delivery
and GitOps deployment architecture for the Edge application.

---

## 2. Problem Statement

Autonomous vehicle applications require communication
between mobile equipment and services capable of processing
vehicle information and issuing control decisions.

A centralized remote application may introduce additional
network dependencies and communication delays.

Edge computing provides an architectural approach in
which application processing is located closer to the
network access infrastructure.

However, introducing an Edge service into a private
5G environment requires several technical capabilities:

- Integration between vehicle simulation and simulated UEs.
- Functional transport through the 5G user plane.
- Application-level communication protocols.
- Reliable vehicle lifecycle management.
- Reproducible application deployment.
- Controlled application version management.
- Validation of the complete communication path.

Phase 6 addresses these integration requirements.

It establishes a functional baseline before introducing
independent network slices and differentiated QoS policies.

---

## 3. Phase Objectives

The principal objectives are:

1. Implement simulated autonomous vehicle behavior.
2. Integrate Python vehicle agents with UERANSIM.
3. Transmit vehicle telemetry through free5GC.
4. Implement an Edge application using FastAPI.
5. Detect potential collisions at a simulated intersection.
6. Deliver vehicle control commands.
7. Validate command reception and completion.
8. Deploy the Edge application on Kubernetes.
9. Automate container image validation and publication.
10. Integrate the application with Argo CD.
11. Validate application connectivity after GitOps migration.
12. Document experimental results and limitations.

The phase focuses on functional integration.

Network slicing and controlled QoS evaluation are addressed
in subsequent phases.

---

## 4. Technology Selection

| Technology | Role in Phase 6 |
|---|---|
| free5GC | Private 5G Standalone Core |
| UERANSIM | Simulated gNB and UE |
| Python | Vehicle simulation |
| FastAPI | Edge application and REST API |
| Docker | Application containerization |
| K3s | Kubernetes application execution |
| Helm | Parameterized Kubernetes manifests |
| GitHub | Source code and configuration management |
| GitHub Actions | Continuous integration |
| GHCR | Private container image registry |
| Argo CD | GitOps deployment management |
| Bash | Vehicle process orchestration |
| Linux policy routing | UE-specific application routing |
| HTML, CSS and JavaScript | Baseline vehicle visualization |

These technologies were selected to preserve the
existing cloud-native architecture while introducing
application-level functionality.

No additional virtual machine was required.

---

## 5. Experimental Infrastructure

The project retains the two-VM architecture established
during the previous phases.

| Parameter | VM1 — 5g-core | VM2 — 5g-ran |
|---|---|---|
| Operating system | Ubuntu Server 24.04 | Ubuntu Server 24.04 |
| Host-only IP | 192.168.56.10 | 192.168.56.20 |
| Main component | free5GC | UERANSIM |
| Additional component | Edge application | Vehicle agents |
| Kubernetes | K3s | Not required |
| Deployment management | Argo CD and Helm | Bash scripts |

The 5G Core and Edge service operate in separate
Kubernetes namespaces.

The simulated radio access network and vehicle
applications execute on VM2.

> **Figure 6.1 — Experimental infrastructure**
>
> Insert a screenshot showing the two virtual machines
> and their allocated resources.
>
> Source: VirtualBox Manager or existing infrastructure
> evidence from the previous phases.

---

## 6. Global Architecture

```mermaid
flowchart TD
    subgraph RAN["VM2 — Radio Access and Vehicles"]
        CAR1["CAR-01 Python Agent"]
        CAR2["CAR-02 Python Agent"]
        UE1["UERANSIM UE 1"]
        UE2["UERANSIM UE 2"]
        GNB["UERANSIM gNB"]

        CAR1 --> UE1
        CAR2 --> UE2
        UE1 --> GNB
        UE2 --> GNB
    end

    subgraph CORE["VM1 — K3s"]
        AMF["AMF"]
        SMF["SMF"]
        UPF["UPF"]
        SERVICE["Edge ClusterIP Service"]
        EDGE["FastAPI Edge Application"]
        DASH["Baseline Dashboard"]

        AMF --> SMF
        SMF -->|N4 PFCP| UPF
        UPF --> SERVICE
        SERVICE --> EDGE
        EDGE --> DASH
    end

    GNB -->|N2 NGAP / SCTP| AMF
    GNB -->|N3 GTP-U| UPF
```

The architecture separates the control plane from the
user plane.

The control plane establishes UE registration and PDU
sessions through the AMF and SMF.

The user plane transports application traffic through
the gNB and UPF to the Edge service.

The Edge application processes vehicle information
and exposes application state through its REST API.

> **Figure 6.2 — Global application and 5G architecture**
>
> Use the rendered Mermaid diagram above.

---

## 7. Baseline Network Configuration

The network parameters established in the previous
phases are preserved.

| Parameter | Value |
|---|---|
| PLMN | 001/01 |
| Baseline SST | 1 |
| Baseline SD | 000001 |
| DNN | auto5g-telemetry |
| UE address pool | 10.61.0.0/16 |
| AMF NodePort | 31412/SCTP |
| Kubernetes Pod CIDR | 10.42.0.0/16 |
| Kubernetes Service CIDR | 10.43.0.0/16 |
| Edge Service IP | 10.43.250.218 |
| Edge Service port | 8000/TCP |

Both telemetry and safety traffic use the same
baseline PDU session for each vehicle.

This design intentionally avoids introducing additional
network configuration complexity before validating
the application itself.

Independent traffic slices will be introduced in Phase 7.

---

## 8. Autonomous Vehicle Simulation

### 8.1 Simulation Model

The vehicles are represented by Python agents operating
inside a two-dimensional environment.

Each agent maintains:

- Vehicle identifier.
- Cartesian position.
- Direction.
- Current speed.
- Battery level.
- Operational state.
- Application communication counters.

UERANSIM is responsible for simulated 5G connectivity.

The Python application is responsible for movement
and vehicle behavior.

This separation allows network functionality and
application logic to be evaluated independently.

### 8.2 Initial Scenario

| Parameter | CAR-01 | CAR-02 |
|---|---|---|
| Initial position | (20,100) | (100,20) |
| Direction | EAST | NORTH |
| Initial speed | 10 m/s | 10 m/s |
| Common intersection | (100,100) | (100,100) |

The vehicles operate within a 200 m by 200 m area.

Their trajectories cross at a common intersection.

Each vehicle stops when reaching the boundary of
the simulation area.

### 8.3 Application Communication

| Operation | Configured interval |
|---|---|
| Vehicle movement update | 100 ms |
| Telemetry publication | 500 ms |
| Safety position publication | 500 ms |
| Command polling | 200 ms |

These intervals represent application configuration
parameters.

They do not represent measured 5G network latency.

> **Figure 6.3 — Vehicle agent implementation**
>
> Insert a screenshot of vehicles/src/agent.py showing
> movement updates, telemetry transmission and command
> processing.
>
> Use the reviewed vehicle integration revision a4d6b62.

> **Figure 6.4 — Vehicle trajectories**
>
> Insert the baseline dashboard or an architectural
> diagram showing the perpendicular trajectories of
> CAR-01 and CAR-02.

---

## 9. Integration with UERANSIM

### 9.1 UE Lifecycle

Each simulated vehicle uses a separate UE identity.

The vehicle launcher performs the following operations:

1. Start the UERANSIM UE process.
2. Wait for UE registration.
3. Wait for PDU session establishment.
4. Identify the assigned UE address.
5. Identify the corresponding TUN interface.
6. Configure vehicle-specific policy routing.
7. Verify connectivity to the Edge application.
8. Start the Python vehicle agent.
9. Manage controlled termination and cleanup.

This automation reduces manual configuration and
supports reproducible integration experiments.

### 9.2 Source-Based Policy Routing

The laboratory assigns dedicated routing tables to
each vehicle and application stream.

| Vehicle | Telemetry table | Safety table |
|---|---|---|
| CAR-01 | 2001 | 2002 |
| CAR-02 | 2003 | 2004 |

During Phase 6, each vehicle uses a single baseline
PDU session.

The Python agent binds its HTTP communication to
the corresponding UE source address.

The policy routing configuration ensures that
application traffic follows the intended UE network
path rather than the VM management network.

The routing implementation also provides rollback
journals and a dedicated cleanup mechanism.

> **Figure 6.5 — UE registration and PDU session**
>
> Insert the saved gNB or vehicle logs showing successful
> NG Setup, RRC Setup and PDU session establishment.

> **Figure 6.6 — Vehicle policy routing**
>
> Insert the saved successful integration output showing
> car01tun0, car02tun0, distinct source addresses and
> routing tables 2001 and 2003.

### 9.3 Security Considerations

The vehicle launcher requires elevated privileges
for network configuration.

The Python vehicle application executes under an
unprivileged user account.

Private subscriber profiles are maintained outside
the public source configuration.

Authentication keys must not appear in report figures.

---

## 10. Edge Application Implementation

The Edge application is implemented using FastAPI.

Its principal responsibilities include:

- Collecting vehicle telemetry.
- Collecting safety position updates.
- Maintaining current vehicle state.
- Detecting potential collisions.
- Generating vehicle control commands.
- Processing command acknowledgements.
- Maintaining an application event history.
- Exposing state to a visualization interface.

### 10.1 REST API

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Verify application availability |
| POST | /telemetry | Receive vehicle telemetry |
| POST | /safety/position | Receive safety position |
| GET | /vehicles | Retrieve current vehicle states |
| GET | /events | Retrieve application events |
| GET | /vehicles/{vehicle_id}/commands | Retrieve control commands |
| POST | /commands/{command_id}/ack | Acknowledge a command |

The API contract provides an explicit interface
between independently developed project components.

> **Figure 6.7 — Edge REST API**
>
> Insert the FastAPI OpenAPI interface or the corresponding
> application source showing the implemented endpoints.
>
> Do not expose the service publicly to obtain this figure.

### 10.2 Collision Detection

The collision detection mechanism evaluates the
positions, directions and speeds of active vehicles.

For the perpendicular-intersection scenario, the
application estimates their arrival times at the
common intersection.

When the estimated movement creates a collision
risk, the Edge application can issue a control
command to one of the vehicles.

### 10.3 Supported Control Commands

| Command | Intended effect |
|---|---|
| STOP | Reduce speed to 0 m/s |
| SLOW_DOWN | Reduce speed to 3 m/s |
| RESUME | Restore speed to 10 m/s |

The successful two-vehicle experiment demonstrated
SLOW_DOWN and RESUME.

The STOP command is supported by the implementation
but was not required by the successful historical
collision experiment.

### 10.4 Command Acknowledgements

The vehicle acknowledges command reception and
completion.

The application records these transitions in
its event history.

```mermaid
sequenceDiagram
    participant V as Vehicle Agent
    participant E as Edge Application

    V->>E: Safety position update
    E->>E: Evaluate collision risk
    E->>E: Create SLOW_DOWN command
    V->>E: Poll commands
    E-->>V: SLOW_DOWN
    V->>E: RECEIVED acknowledgement
    V->>V: Reduce speed
    V->>E: COMPLETED acknowledgement
```

The command exchange operates at application level.

The mechanism represents an academic simulation and
does not establish certified physical vehicle safety.

> **Figure 6.8 — Command lifecycle**
>
> Use the rendered sequence diagram above.

---

## 11. Application Validation Before 5G Integration

The Edge and vehicle implementations were first
validated independently.

### 11.1 Automated Tests

| Component | Tests passed | Tests failed |
|---|---|---|
| Edge application | 12 | 0 |
| Vehicle integration | 72 | 0 |

Additional independent checks validated routing,
recovery and vehicle process lifecycle behavior.

The Edge contribution was reviewed at revision
444a1cf.

The vehicle contribution was reviewed at revision
a4d6b62.

> **Figure 6.9 — Automated Edge tests**
>
> Insert the historical pytest output showing 12 passed.

> **Figure 6.10 — Automated vehicle tests**
>
> Insert the historical validation output showing
> 72 passed.

### 11.2 Local Docker Integration

Before introducing the complete 5G transport path,
the Edge application was executed inside a local
Docker container.

Two vehicle agents communicated directly with
the containerized application.

| Metric | Result |
|---|---|
| Approximate duration | 30 seconds |
| Successful position requests | 244 |
| Recorded request errors | 0 |
| Control commands | 2 |
| Acknowledgements | 4 |
| Application events | 7 |

This experiment demonstrated application logic
independently of the private 5G network.

It must not be interpreted as a network performance
test.

---

## 12. Initial Kubernetes Deployment

### 12.1 Manual Image Delivery

The first Edge container was built on the development
workstation using Docker.

The image was:

1. Built locally.
2. Exported as a TAR archive.
3. Protected by a SHA256 checksum.
4. Transferred to VM1.
5. Verified before import.
6. Imported into the K3s container runtime.
7. Deployed using Helm.

This approach supported initial integration without
requiring a remote container registry.

However, each application update required manual
image preparation and transfer.

This limitation motivated the later CI and GitOps
integration.

### 12.2 Helm Deployment

The Edge Helm chart defines two principal resources:

- Kubernetes Deployment.
- Kubernetes ClusterIP Service.

The Deployment runs a single application replica.

The Service exposes the application inside the
Kubernetes network.

| Parameter | Configuration |
|---|---|
| Namespace | auto5g-edge |
| Deployment | auto5g-edge |
| Replicas | 1 |
| Deployment strategy | Recreate |
| CPU request | 100m |
| CPU limit | 500m |
| Memory request | 128Mi |
| Memory limit | 256Mi |
| Application port | 8000 |

The single-replica architecture reflects the
in-memory application state.

A Recreate strategy prevents simultaneous execution
of independent application instances with inconsistent
vehicle and command state.

### 12.3 Health Management

The Deployment uses:

- Startup probe.
- Readiness probe.
- Liveness probe.

All three probes use the application health endpoint.

### 12.4 Container Hardening

The container configuration includes:

- Non-root execution.
- UID and GID 65534.
- RuntimeDefault seccomp profile.
- Disabled privilege escalation.
- Removal of Linux capabilities.
- Disabled automatic ServiceAccount token mounting.
- CPU and memory resource constraints.

These measures reduce unnecessary container privileges.

> **Figure 6.11 — Initial Kubernetes deployment**
>
> Insert the historical Edge Pod and Service status
> from the manual Helm deployment.

---

## 13. Initial 5G Integration Experiments

The first single-vehicle experiment successfully
established a baseline PDU session.

Application traffic initially reached the Edge
service through the 5G user plane.

The experiment subsequently experienced a radio
link failure and application request errors.

### 13.1 Recorded Results

| Stream | Successful | Failed |
|---|---|---|
| Telemetry | 436 | 65 |
| Safety | 434 | 63 |
| Total | 870 | 128 |

The observed application request success rate was:

    870 / 998 x 100 = 87.17 percent

The experiment demonstrated initial end-to-end
connectivity but did not establish uninterrupted
application availability.

### 13.2 GTP-U Observation

A packet capture was collected on the N3 interface.

| Parameter | Observation |
|---|---|
| Total captured packets | 9448 |
| Uplink packets | 4726 |
| Downlink packets | 4722 |
| Capture drops | 0 |

These observations confirm GTP-U traffic activity.

The difference between uplink and downlink packet
counts does not establish network packet loss.

> **Figure 6.12 — GTP-U traffic capture**
>
> Insert a sanitized view of the historical
> car01-gtpu.pcap capture showing N3 GTP-U traffic.
>
> Do not include private subscriber authentication data.

### 13.3 Identified Limitations

The initial experiments exposed:

- Variable PDU session establishment times.
- Radio link recovery difficulties.
- Application communication interruptions.
- Temporary virtual machine instability.
- Residual routing configuration after interruption.

These observations were retained in the experimental
record and guided subsequent corrections.

---

## 14. Synchronized Two-Vehicle Integration

### 14.1 Synchronization Requirement

The two-vehicle collision scenario requires the
vehicles to begin their movement at approximately
the same time.

Independent UE registration introduces variable
startup delays.

Without synchronization, the first vehicle could
cross the intersection before the second vehicle
begins its simulated movement.

### 14.2 Shared Startup Barrier

A local integration variant of the vehicle launcher
introduced an optional synchronization barrier.

The barrier prevents application agent execution
until a shared startup signal is available.

The mechanism uses:

- START_GATE.
- GATE_TIMEOUT.
- UE process availability checks.
- Bounded waiting.
- Existing lifecycle cleanup.

Both vehicles first establish their PDU sessions.

Both source-bound connectivity checks must succeed.

The controller then releases the shared startup signal.

```mermaid
flowchart TD
    A["Start CAR-01 UE"] --> B["PDU and routing ready"]
    C["Start CAR-02 UE"] --> D["PDU and routing ready"]
    B --> E["Shared readiness validation"]
    D --> E
    E --> F["Release START_GATE"]
    F --> G["Start CAR-01 agent"]
    F --> H["Start CAR-02 agent"]
```

The mechanism was validated in the local
integration environment.

Its official integration into PR #13 remained
pending when this report was prepared.

> **Figure 6.13 — Synchronized vehicle startup**
>
> Insert the saved controller and vehicle logs showing
> CAR-01 READY, CAR-02 READY and the shared gate release.

---

## 15. Successful Collision Avoidance Experiment

### 15.1 Experiment Configuration

The successful experiment was performed on
17 December 2026.

A fresh gNB was started.

CAR-02 was launched first, followed approximately
15 seconds later by CAR-01.

Both vehicles completed their network preparation.

Their application agents started after release
of the shared synchronization signal.

| Parameter | CAR-01 | CAR-02 |
|---|---|---|
| UE source IP | 10.61.0.9 | 10.61.0.7 |
| TUN interface | car01tun0 | car02tun0 |
| Routing table | 2001 | 2003 |
| PDU session | Established | Established |
| Edge health check | HTTP 200 | HTTP 200 |

The observed startup order formed part of the
successful procedure.

It was not proven to be the definitive correction
for the earlier radio link failures.

### 15.2 Collision Scenario Results

The Edge application detected a collision risk.

The predicted intersection arrival times were
approximately 4.9 seconds for both vehicles.

The application issued a SLOW_DOWN command
to CAR-01.

CAR-01 acknowledged reception and completion.

After the risk condition cleared, the Edge
application issued a RESUME command.

CAR-01 subsequently acknowledged this command.

### 15.3 Recorded Events

| Event | Recorded time |
|---|---|
| Collision risk detected | 13:47:43 |
| SLOW_DOWN created | 13:47:43 |
| SLOW_DOWN received | 13:47:43 |
| SLOW_DOWN completed | 13:47:44 |
| RESUME created | 13:47:48 |
| RESUME received | 13:47:48 |
| RESUME completed | 13:47:52 |

The recorded timestamps have second-level resolution.

Identical creation and reception timestamps do
not demonstrate zero communication latency.

> **Figure 6.14 — Collision risk and command events**
>
> Insert the historical events.json output from
> evidence/dual-run-2/events.json showing the seven
> recorded application events.

### 15.4 Application Communication Results

| Vehicle | Telemetry OK | Safety OK | Errors |
|---|---|---|---|
| CAR-01 | 512 | 512 | 0 |
| CAR-02 | 511 | 511 | 0 |
| Total | 1023 | 1023 | 0 |

The final recorded agent checkpoints demonstrate:

- 2046 successful application position requests.
- Zero recorded position request errors.
- Two control commands.
- Four acknowledgements.
- Seven recorded application events.
- Approximately 256 seconds of observed traffic.

The observed application request success rate
was 100 percent at the final recorded checkpoints.

This result does not establish guaranteed
long-duration availability.

> **Figure 6.15 — Successful two-vehicle experiment**
>
> Insert the historical vehicle agent counters
> showing 512/512 and 511/511 successful requests.

### 15.5 Final Vehicle Positions

| Parameter | CAR-01 | CAR-02 |
|---|---|---|
| Final position | (200,100) | (100,200) |
| Final speed | 0 m/s | 0 m/s |
| Final state | STOPPED | STOPPED |

Both vehicles reached their respective simulation
boundaries.

> **Figure 6.16 — Final vehicle states**
>
> Insert the historical vehicles-final.json output
> showing both vehicles and their final positions.

---

## 16. Continuous Integration Architecture

After functional validation, the Edge deployment
was extended with a continuous integration pipeline.

The GitHub Actions workflow is maintained in:

    .github/workflows/edge-ci.yaml

The pipeline performs:

1. Source code checkout.
2. Python environment preparation.
3. Dependency installation.
4. Automated Edge tests.
5. Docker image construction.
6. Container health smoke testing.
7. Temporary container cleanup.
8. Registry authentication.
9. Validated container image publication.

Container publication is restricted to successful
main branch workflows.

Pull requests validate changes without publishing
their container images.

### 16.1 Pipeline Results

The first complete publication pipeline succeeded
in 47 seconds.

| Stage | Duration |
|---|---|
| Checkout | 2 seconds |
| Dependency installation | 9 seconds |
| Automated tests | 2 seconds |
| Container image build | 13 seconds |
| Smoke test | 1 second |
| Registry authentication | 1 second |
| Image publication | 13 seconds |
| Overall workflow | 47 seconds |

The overall workflow includes setup, cleanup
and execution overhead.

> **Figure 6.17 — GitHub Actions CI pipeline**
>
> Insert the successful main branch workflow
> showing tests, Docker build, smoke test and
> GHCR publication.
>
> Reference: PR #16 and its associated main branch run.

---

## 17. Private Container Registry

GitHub Container Registry provides centralized
storage for the validated Edge images.

The package remains private.

Images are published with full Git commit SHA tags.

The Kubernetes deployment additionally references
an immutable SHA256 digest.

### 17.1 Validated Image

Registry repository:

    ghcr.io/baymik-moh01/auto5g-edge

Source revision:

    4265f58bb0839a1b53067c8d53f48b14eb98b472

Validated digest:

    sha256:e126d4b6160a84c5fe1ac223b14c9c12ad5f0defc1f9dd5864fd4e41ba7701d9

Digest pinning ensures that the desired deployment
references the validated image content rather than
a potentially mutable image tag.

### 17.2 Credential Separation

| Credential | Consumer | Purpose |
|---|---|---|
| GITHUB_TOKEN | GitHub Actions | Publish images |
| Read-only PAT | K3s | Download private images |
| Repository credential | Argo CD | Retrieve Git configuration |

The K3s registry credential is stored inside a
Kubernetes Secret.

Secret reference:

    ghcr-pull-secret

Namespace:

    auto5g-edge

The actual token is maintained outside Git.

### 17.3 Registry Validation Results

A temporary Pod was used to validate image retrieval
before modifying the existing Edge Deployment.

| Verification | Result |
|---|---|
| Registry authentication | Successful |
| Image download | Successful |
| Download duration | 39.985 seconds |
| Image size | Approximately 59.85 MiB |
| Pod readiness | 1/1 |
| Container restarts | 0 |
| Health response | HTTP 200 |

The temporary Pod was removed after validation.

> **Figure 6.18 — GHCR package**
>
> Insert the private auto5g-edge package page showing
> the published container version.

> **Figure 6.19 — Kubernetes private image retrieval**
>
> Insert the historical registry test output showing
> successful image pulling, Pod readiness and the
> running SHA256 image digest.

No credential values should appear in either figure.

---

## 18. GitOps Deployment with Argo CD

The final deployment architecture introduces a
dedicated Argo CD Application for Edge.

The existing free5GC Application remains independently
managed.

### 18.1 GitOps Architecture

```mermaid
flowchart TD
    DEV["Developer"] --> GIT["GitHub Repository"]
    GIT --> CI["GitHub Actions"]
    CI --> TEST["Automated Tests"]
    TEST --> BUILD["Docker Build and Smoke Test"]
    BUILD --> GHCR["Private GHCR"]

    GIT --> ARGO["Argo CD"]
    ARGO --> CORE["free5gc Application"]
    ARGO --> EDGE["auto5g-edge Application"]

    EDGE --> POD["Edge Deployment on K3s"]
    GHCR -->|Image pull| POD
    SECRET["Registry Secret"] --> POD
```

GitHub Actions validates and publishes images.

Argo CD retrieves the approved deployment configuration
from Git and reconciles the Kubernetes resources.

K3s retrieves the required container image from GHCR.

The image digest is selected through a versioned
environment configuration.

Image publication does not automatically update
the deployment digest.

### 18.2 Application Configuration

| Parameter | Configuration |
|---|---|
| Application name | auto5g-edge |
| Target revision | main |
| Chart path | edge/helm |
| Release name | auto5g-edge |
| Destination namespace | auto5g-edge |
| Synchronization | Manual |
| Revision history limit | 5 |

The environment-specific values are maintained in:

    gitops/environments/baseline/edge-values.yaml

The Application definition is maintained in:

    gitops/applications/auto5g-edge-baseline.yaml

### 18.3 Independent Application Management

| Application | Responsibility |
|---|---|
| free5gc | Private 5G Core |
| auto5g-edge | Edge computing service |

Separating these applications reduces deployment
coupling between the 5G Core and application layer.

An Edge application update does not require
redeploying the entire 5G Core.

> **Figure 6.20 — Edge GitOps configuration**
>
> Insert the approved Argo CD Application manifest
> and baseline Helm values from PR #17.

---

## 19. Migration from Manual Helm to GitOps

The existing Edge application was initially
managed through manual Helm installation.

The migration objective was to adopt the existing
Kubernetes resources into Argo CD while preserving
the network endpoint already used by the vehicles.

### 19.1 Migration Procedure

The procedure consisted of:

1. Validating the published GHCR image.
2. Configuring the Kubernetes registry Secret.
3. Adding digest and imagePullSecrets support.
4. Defining the Edge Argo CD Application.
5. Retrieving the desired configuration from Git.
6. Reviewing the desired and live manifests.
7. Performing a controlled synchronization.
8. Verifying the deployed image.
9. Verifying the original Service identity.
10. Performing a post-deployment functional test.

Prune, Force and Replace were not enabled.

The historical Helm release was not uninstalled.

### 19.2 Service Preservation

| Parameter | Before migration | After migration |
|---|---|---|
| Service name | auto5g-edge | auto5g-edge |
| ClusterIP | 10.43.250.218 | 10.43.250.218 |
| Service port | 8000 | 8000 |

The Service UID remained unchanged:

    d49e9012-b3e6-4e44-b832-6e19a7be55c7

This verifies that the original Service was
preserved rather than recreated.

The vehicle configurations did not require
an endpoint modification.

The Edge Pod was replaced as expected.

Its in-memory state was reset during the migration.

### 19.3 Final Deployment Results

| Resource | Observed state |
|---|---|
| free5gc Application | Synced / Healthy |
| auto5g-edge Application | Synced / Healthy |
| free5GC Pods | 12/12 Ready |
| Edge Pod | 1/1 Ready |
| Edge container restarts | 0 |
| Edge rollout | Successful |
| Edge health | HTTP 200 |
| Running image digest | Matches validated digest |

The GitOps synchronization used revision:

    be42135dc5ed68bf4ff97ed56455a61914f8fd61

> **Figure 6.21 — Argo CD synchronization**
>
> Insert the successful Edge application tree showing
> the Deployment, Service, ReplicaSets and new Pod.

> **Figure 6.22 — Final Kubernetes validation**
>
> Insert the terminal output showing the running
> image digest, preserved Service IP and UID,
> successful rollout and HTTP health response.

---

## 20. Post-GitOps Functional Regression

### 20.1 Objective

A final experiment was performed to verify that the
GitOps-managed Edge application remained accessible
through the actual 5G user plane.

The experiment used one simulated vehicle.

It did not repeat the complete two-vehicle
collision avoidance scenario.

### 20.2 Experimental Results

CAR-01 successfully established a new baseline
PDU session.

Its assigned source address was:

    10.61.0.10

The Edge application received both telemetry
and safety position requests through free5GC.

| Metric | Result |
|---|---|
| Telemetry requests successful | 451 |
| Safety requests successful | 451 |
| Total successful requests | 902 |
| Recorded errors | 0 |
| Observed success rate | 100% |
| Approximate duration | 225 seconds |

The application logs showed requests arriving
from the UPF Pod address.

Both Argo CD Applications remained Synced and
Healthy during the supplied validation checks.

### 20.3 Vehicle State

The active vehicle snapshot reported:

| Parameter | Value |
|---|---|
| Vehicle | CAR-01 |
| Position | (200,100) |
| Speed | 0 m/s |
| Direction | EAST |
| Battery | 98.9% |
| Telemetry active | True |
| Safety active | True |

The vehicle reached its simulation boundary.

No collision avoidance command was expected
during this single-vehicle experiment.

> **Figure 6.23 — Post-GitOps vehicle communication**
>
> Insert the historical vehicle state and Edge HTTP
> logs showing telemetry and safety requests.

> **Figure 6.24 — Final smoke test counters**
>
> Insert the saved CAR-01 log showing 451 successful
> telemetry requests and 451 successful safety
> position requests.

---

## 21. Vehicle Lifecycle and Cleanup

The vehicle processes were stopped using controlled
SIGTERM termination.

The launcher removed the associated network
configuration.

The final verification confirmed:

- No remaining vehicle agent process.
- No remaining UE process.
- No vehicle TUN interface.
- No residual vehicle policy routing rules.
- No residual routes in table 2001.
- No remaining vehicle routing journal.

The gNB remained operational.

This controlled shutdown procedure was validated
during both the successful two-vehicle experiment
and the post-GitOps smoke test.

An earlier interrupted experiment required manual
routing recovery.

Consequently, the results establish successful
controlled cleanup rather than guaranteed recovery
from every possible termination condition.

> **Figure 6.25 — Controlled shutdown**
>
> Insert the terminal output showing the CAR-01
> termination messages and clean policy routing state.

---

## 22. Experimental Results Summary

| Experiment | Successful requests | Failed requests | Result |
|---|---|---|---|
| Local Docker integration | 244 | 0 | PASS |
| Initial extended 5G single-vehicle test | 870 | 128 | PARTIAL |
| Successful 5G two-vehicle test | 2046 | 0 | PASS |
| Post-GitOps 5G smoke test | 902 | 0 | PASS |

The observed application success rate is calculated as:

    Success rate = successful / total attempted x 100

```mermaid
xychart-beta
    title "Recorded application position requests"
    x-axis ["Local Docker", "Initial 5G", "Dual vehicle", "GitOps smoke"]
    y-axis "Successful requests" 0 --> 2200
    bar [244, 870, 2046, 902]
```

The experiments differ in duration, vehicle count
and operating conditions.

These totals are not comparative measurements of
5G throughput.

A higher request count does not demonstrate
improved radio performance.

GitOps improves application deployment management,
not inherently the performance of the radio network.

> **Figure 6.26 — Experimental request counts**
>
> Use the rendered chart above with its interpretation.

---

## 23. Challenges and Engineering Decisions

| Challenge | Engineering response |
|---|---|
| Independent vehicle startup delays | Shared synchronization barrier |
| Variable PDU establishment duration | Bounded startup timeout |
| Radio link recovery failures | Controlled recovery and fresh integration attempt |
| Residual policy routing | Journal-based cleanup |
| Manual image transfer | CI and GHCR publication |
| Private registry access | Read-only registry credential |
| Mutable image references | SHA256 digest pinning |
| Deployment management coupling | Separate Argo CD Applications |
| Service endpoint preservation | Controlled resource adoption |
| Temporary infrastructure instability | Documented limitation and short functional tests |

The laboratory experienced intermittent guest kernel
soft-lockup warnings and Kubernetes NodeNotReady events.

These observations were investigated.

However, the exact causal relationships between
virtualization behavior, radio link failures and
application timeouts were not established.

Major workstation reconfiguration was excluded
from the academic project scope.

The validated infrastructure was retained.

---

## 24. Security and Operational Considerations

The Phase 6 design introduces several engineering
and security controls:

- Non-root application execution.
- Restricted container privileges.
- Resource constraints.
- Application health monitoring.
- Private container image storage.
- Separation of publication and retrieval credentials.
- Immutable image digest references.
- Git-based deployment configuration.
- Controlled synchronization.
- Private subscriber configuration management.
- Controlled process lifecycle management.

These controls improve the structure and
maintainability of the laboratory environment.

They do not establish production-grade security.

The Edge API remains intended for an isolated
academic network.

Application-level authentication, persistent state,
high availability and certified safety mechanisms
remain outside the current baseline scope.

---

## 25. Limitations and Future Work

The following limitations remain at the end of
Phase 6:

- Both application streams use the same baseline
  PDU session.
- Independent Safety and Telemetry slices are
  not yet functionally validated.
- Differentiated QoS enforcement is not yet validated.
- Network latency and jitter require dedicated tests.
- The Edge application maintains state in memory.
- The Kubernetes environment contains a single node.
- Long-duration stability is not established.
- Virtualized infrastructure interruptions were observed.
- GitOps synchronization remains manual.
- The official synchronized vehicle launcher
  integration remains pending in PR #13.
- The separate final dashboard contribution
  remains pending review.

Phase 6 establishes a functional integration baseline.

It does not claim deterministic communication,
guaranteed network availability or certified
autonomous vehicle safety.

---

## 26. Repository and Deliverable Status

| Contribution | Status at reporting date |
|---|---|
| Edge implementation — PR #14 | Merged |
| Helm and GHCR workflow — PR #16 | Merged |
| Edge GitOps integration — PR #17 | Merged |
| Vehicle integration — PR #13 | Open |
| Local synchronization correction | Validated |
| Final dashboard — PR #11 | Pending review |
| Phase 6 documentation | Prepared |

The historical vehicle revision a4d6b62 and the
locally modified synchronization launcher were
used for the successful integration experiments.

Their successful validation must be distinguished
from their official repository merge status.

Supporting technical documents:

- architecture/phase-6-edge-integration.md
- integration/phase-6-recovery-and-incidents.md
- phase-6-reproduction-guide.md
- phase-6-validation-results.md

The technical integration objectives were
successfully demonstrated.

Formal Phase 6 closure remains conditional on
the remaining repository review and documentation
integration.

---

## 27. Transition to Phase 7 — Network Slicing

The current baseline uses one PDU session per
vehicle for both application traffic streams.

The next phase will introduce two distinct
network configurations.

| Parameter | Telemetry | Safety |
|---|---|---|
| Planned SST | 1 | 2 |
| Planned SD | 000001 | 000002 |
| Planned DNN | auto5g-telemetry | auto5g-safety |
| Planned UE pool | 10.61.0.0/16 | 10.60.0.0/16 |
| Traffic type | Vehicle monitoring | Safety position and control |

Phase 7 will validate:

- Slice-specific configuration.
- Subscriber authorization for both slices.
- Independent PDU sessions.
- Separate UE source addresses.
- Traffic-specific routing.
- Application source binding.
- Successful communication through both slices.

Differentiated QoS configuration and controlled
performance evaluation will be addressed in Phase 8.

The proposed slice configuration is a future
implementation target, not a completed result.

---

## 28. Conclusion

Phase 6 successfully extended the private 5G
Standalone infrastructure with an Edge computing
application and simulated autonomous vehicles.

The application exchanged telemetry and safety
position information through the existing free5GC
and UERANSIM infrastructure.

A synchronized two-vehicle experiment demonstrated
collision risk detection, SLOW_DOWN and RESUME
command delivery, and command acknowledgements.

The successful experiment recorded 2046 application
position requests with no reported errors at the
final available checkpoints.

The Edge application was initially deployed using
a locally imported container image.

It was subsequently migrated to a private GHCR
image delivery architecture with continuous
integration and Argo CD deployment management.

The migration preserved the original Kubernetes
Service and its network endpoint.

The final single-vehicle regression experiment
recorded 902 successful application position requests
with no reported errors at the final checkpoint.

Controlled vehicle shutdown and routing cleanup
were also successfully validated.

The results establish a functional foundation
for network slicing and subsequent QoS evaluation.

The remaining infrastructure limitations and
repository integration requirements are retained
explicitly in the technical documentation.

---

## 29. References and Evidence

### 29.1 Project Documentation

- Phase 4 deployment and validation documentation.
- Phase 5 RAN integration architecture.
- Phase 5 reproduction guide.
- Phase 5 validation results.
- Phase 6 Edge integration architecture.
- Phase 6 recovery and incident documentation.
- Phase 6 reproduction guide.
- Phase 6 experimental validation results.
- Project API and simulation contracts.

### 29.2 Repository Contributions

- PR #13 — Vehicle and UERANSIM integration.
- PR #14 — Edge application.
- PR #16 — Helm chart and GHCR publication.
- PR #17 — Edge Argo CD integration.

### 29.3 Operational Evidence

VM1:

    ~/auto5g-phase6/evidence/
    ~/auto5g-phase6/evidence/dual-run-2/
    ~/auto5g-phase6/evidence/gitops/
    ~/auto5g-phase6/evidence/gitops-smoke/

VM2:

    ~/auto5g-phase6/evidence/dual-run-2/
    ~/auto5g-phase6/evidence/gitops-smoke/

The report figures should be generated from
the corresponding historical evidence whenever
they describe completed experiments.

New screenshots must not be presented as
historical experimental evidence.

Raw evidence must be reviewed before sharing
to protect registry credentials and private
subscriber authentication data.
