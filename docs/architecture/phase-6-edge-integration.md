# Phase 6 — Edge and Vehicle Integration Architecture

## 1. Purpose

Phase 6 extends the functional 5G Standalone infrastructure
established during Phase 5 with an Edge application and
simulated autonomous vehicles.

The objective is to validate application-level communication
through the 5G user plane, demonstrate a collision avoidance
scenario, and establish a reproducible DevOps deployment
architecture.

This phase provides the functional baseline required for
network slicing and QoS evaluation in subsequent phases.

## 2. Objectives

- Integrate simulated vehicles with UERANSIM UEs.
- Transmit vehicle telemetry through the 5G network.
- Process safety position updates at the Edge.
- Detect potential collisions between vehicles.
- Deliver vehicle control commands and acknowledgements.
- Deploy the Edge application on Kubernetes.
- Automate container testing, building and publication.
- Manage the Edge deployment through Argo CD.
- Validate application communication after GitOps migration.

## 3. Infrastructure Topology

The existing two-VM architecture is preserved.

| Component | VM1 — 5g-core | VM2 — 5g-ran |
|---|---|---|
| Operating system | Ubuntu Server 24.04 | Ubuntu Server 24.04 |
| Host-only IP | 192.168.56.10 | 192.168.56.20 |
| Kubernetes | K3s | Not required |
| 5G software | free5GC v4.2.2 | UERANSIM v3.3.0 |
| Application | FastAPI Edge server | Python vehicle agents |
| Deployment management | Helm and Argo CD | Bash lifecycle scripts |

The 5G Core and Edge application share the same K3s
cluster but operate in separate namespaces.

No additional virtual machine is required.

## 4. Logical Architecture

```mermaid
flowchart TD
    subgraph VM2["VM2 — 5g-ran"]
        C1["CAR-01 Python Agent"]
        C2["CAR-02 Python Agent"]
        UE1["UERANSIM UE 1"]
        UE2["UERANSIM UE 2"]
        GNB["UERANSIM gNB"]

        C1 --> UE1
        C2 --> UE2
        UE1 --> GNB
        UE2 --> GNB
    end

    subgraph VM1["VM1 — 5g-core / K3s"]
        AMF["AMF"]
        SMF["SMF"]
        UPF["UPF"]
        SVC["Edge ClusterIP Service"]
        EDGE["FastAPI Edge Pod"]
        DASH["Baseline Web Dashboard"]

        AMF --> SMF
        SMF -->|N4 PFCP| UPF
        UPF -->|Application traffic| SVC
        SVC --> EDGE
        EDGE --> DASH
    end

    GNB -->|N2 NGAP / SCTP| AMF
    GNB -->|N3 GTP-U| UPF
```

The control plane establishes UE registration and
PDU sessions.

The user plane transports application traffic between
the simulated vehicles and the Edge application.

## 5. Network Configuration

| Parameter | Value |
|---|---|
| PLMN | 001/01 |
| Baseline SST | 1 |
| Baseline SD | 000001 |
| DNN | auto5g-telemetry |
| UE address pool | 10.61.0.0/16 |
| Kubernetes Pod CIDR | 10.42.0.0/16 |
| Kubernetes Service CIDR | 10.43.0.0/16 |
| AMF NodePort | 31412/SCTP |
| N3 interface | UDP/2152 |
| N4 interface | UDP/8805 |
| Edge Service IP | 10.43.250.218 |
| Edge Service port | TCP/8000 |

The baseline configuration intentionally uses a single
PDU session per vehicle.

Both telemetry and safety application streams use this
session.

Independent network slices and differentiated QoS
enforcement are not implemented in Phase 6.

## 6. Vehicle Simulation

The vehicles are implemented as Python agents.

UERANSIM provides the simulated UE and radio access
network. The Python agents implement vehicle movement
and application-level behavior.

### 6.1 Initial Vehicle Configuration

| Parameter | CAR-01 | CAR-02 |
|---|---|---|
| Initial X position | 20 m | 100 m |
| Initial Y position | 100 m | 20 m |
| Direction | EAST | NORTH |
| Initial speed | 10 m/s | 10 m/s |
| Intersection | (100,100) | (100,100) |

The simulation operates within a 200 m by 200 m area.

Vehicles stop when reaching the simulation boundary.

### 6.2 Application Traffic

Each vehicle produces two logical traffic streams:

- Telemetry updates.
- Safety position updates.

The vehicle agent also polls the Edge server for
control commands and acknowledges received commands.

Nominal agent timing:

| Operation | Interval |
|---|---|
| Movement update | 100 ms |
| Telemetry publication | 500 ms |
| Safety position publication | 500 ms |
| Command polling | 200 ms |

These values are application configuration intervals,
not measured 5G network latency.

### 6.3 Vehicle Source Binding

The vehicle agent binds its HTTP sessions to the
IP address assigned to its UE PDU session.

This prevents application traffic from bypassing the
5G network through the VM management interface.

In baseline mode, both application streams use the
same UE source IP.

## 7. Vehicle Lifecycle Management

The UERANSIM lifecycle scripts automate:

1. UE process startup.
2. PDU session discovery.
3. TUN interface identification.
4. Source-based policy routing configuration.
5. Source-bound Edge connectivity verification.
6. Python agent execution.
7. Controlled shutdown.
8. Routing and TUN cleanup.

The vehicle launcher requires elevated privileges for
network configuration.

The Python vehicle agent runs under an unprivileged
user account.

### 7.1 Policy Routing

Dedicated routing tables isolate the routing
configuration of each vehicle and application stream.

| Vehicle | Telemetry table | Safety table |
|---|---|---|
| CAR-01 | 2001 | 2002 |
| CAR-02 | 2003 | 2004 |

Only the required baseline routing tables are used
during single-session operation.

The routing manager maintains rollback journals and
supports cleanup after controlled termination.

### 7.2 Synchronized Vehicle Startup

Independent UE registration and PDU session
establishment introduce variable startup delays.

Starting the application agents immediately after
individual UE registration can prevent the intended
collision scenario.

A shared startup barrier was validated during the
two-vehicle integration test.

The mechanism waits until both vehicles have completed
network preparation before allowing simultaneous
agent execution.

The tested integration variant uses:

- START_GATE: shared startup signal file.
- GATE_TIMEOUT: bounded synchronization timeout.

The synchronization modification was validated locally.

Its integration into the official vehicle launcher
remains pending in PR #13 at the time of writing.

## 8. Edge Application

The Edge application is implemented using FastAPI.

Its responsibilities include:

- Receiving vehicle telemetry.
- Receiving safety position updates.
- Maintaining current vehicle state.
- Detecting potential intersection collisions.
- Generating control commands.
- Processing command acknowledgements.
- Maintaining an application event history.
- Providing data to the baseline web dashboard.

### 8.1 API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Application health |
| POST | /telemetry | Receive vehicle telemetry |
| POST | /safety/position | Receive safety position |
| GET | /vehicles | Retrieve vehicle state |
| GET | /events | Retrieve application events |
| GET | /vehicles/{vehicle_id}/commands | Poll vehicle commands |
| POST | /commands/{command_id}/ack | Acknowledge command |

The API contract is maintained separately under the
contracts directory.

### 8.2 Collision Detection

The Edge application evaluates the positions,
directions and speeds of active vehicles.

For the baseline perpendicular-intersection scenario,
it estimates whether two vehicles may arrive at the
intersection within an unsafe time interval.

When a collision risk is detected, the application
can issue a vehicle control command.

The mechanism is an academic application-level
simulation and does not represent a certified
autonomous vehicle safety system.

### 8.3 Vehicle Control Commands

| Command | Target behavior |
|---|---|
| STOP | Reduce speed to 0 m/s |
| SLOW_DOWN | Reduce speed to 3 m/s |
| RESUME | Return to 10 m/s |

The successful two-vehicle experiment validated
SLOW_DOWN and RESUME commands.

Command reception and completion acknowledgements
were also validated.

### 8.4 Application State

The baseline Edge implementation maintains vehicle,
command and event state in memory.

Consequently:

- A single application replica is used.
- Application state is reset after Pod replacement.
- Previous test evidence must be saved before restarting.
- Persistent state and distributed coordination are
  outside the current baseline scope.

## 9. Kubernetes Deployment

The Edge application is deployed in the auto5g-edge
namespace.

The Kubernetes resources are managed using a dedicated
Helm chart.

Chart location:

    edge/helm/

Environment configuration:

    gitops/environments/baseline/edge-values.yaml

### 9.1 Deployment Configuration

| Parameter | Value |
|---|---|
| Deployment name | auto5g-edge |
| Namespace | auto5g-edge |
| Replicas | 1 |
| Strategy | Recreate |
| Container port | 8000 |
| CPU request | 100m |
| CPU limit | 500m |
| Memory request | 128Mi |
| Memory limit | 256Mi |

The Recreate strategy avoids simultaneous execution of
multiple independent in-memory Edge instances.

It introduces a short application interruption during
Pod replacement.

### 9.2 Health Probes

All Kubernetes health probes use the /health endpoint.

| Probe | Period | Failure threshold |
|---|---|---|
| Startup | 2 seconds | 15 |
| Readiness | 5 seconds | 3 |
| Liveness | 10 seconds | 3 |

The startup probe allows the application to initialize
before normal liveness and readiness checks begin.

### 9.3 Service Configuration

| Parameter | Value |
|---|---|
| Name | auto5g-edge |
| Type | ClusterIP |
| ClusterIP | 10.43.250.218 |
| Port | 8000 |
| Target port | http |
| Selector | app: auto5g-edge |

The Service provides a stable endpoint independently
of the Edge Pod IP.

The assigned ClusterIP is an observed value from the
current laboratory cluster, not a portable static
address guaranteed on a new cluster.

The existing Service IP and UID were preserved during
migration to Argo CD.

## 10. Container Security

The Edge container uses the following restrictions:

- Non-root execution.
- User ID 65534.
- Group ID 65534.
- RuntimeDefault seccomp profile.
- Privilege escalation disabled.
- All Linux capabilities dropped.
- Automatic ServiceAccount token mounting disabled.
- CPU and memory resource limits.

The application is intended for the isolated laboratory
network.

Application-level authentication and production-grade
vehicle identity management are outside the baseline
scope.

## 11. Container Image Delivery

### 11.1 Initial Manual Deployment

The first Edge deployment was validated using a
locally built Docker image.

The image was exported as a TAR archive, transferred
to VM1 and imported into the K3s container runtime.

This method supported initial integration testing but
required manual image transfer.

### 11.2 Registry-Based Deployment

The final deployment uses GitHub Container Registry
(GHCR).

Registry repository:

    ghcr.io/baymik-moh01/auto5g-edge

The package remains private.

The CI workflow publishes validated container images
using full Git commit SHA tags.

The baseline deployment additionally pins the image
using an immutable SHA256 digest.

### 11.3 Validated Image

Source commit:

    4265f58bb0839a1b53067c8d53f48b14eb98b472

Image digest:

    sha256:e126d4b6160a84c5fe1ac223b14c9c12ad5f0defc1f9dd5864fd4e41ba7701d9

This image was successfully pulled and executed on
the K3s cluster before GitOps synchronization.

## 12. Continuous Integration

The Edge CI workflow is defined in:

    .github/workflows/edge-ci.yaml

The workflow performs:

1. Repository checkout.
2. Python environment preparation.
3. Dependency installation.
4. Edge unit tests.
5. Docker image building.
6. Container startup and health smoke testing.
7. Temporary container cleanup.
8. GHCR authentication on approved main branch pushes.
9. Validated image publication.

Pull request workflows validate the application without
publishing container images.

Image publication occurs only after successful
validation on the main branch.

The first complete publication pipeline succeeded
in 47 seconds.

## 13. Registry Authentication

Two different credentials are used for container
publication and retrieval.

| Credential | Consumer | Purpose |
|---|---|---|
| GITHUB_TOKEN | GitHub Actions | Publish validated images |
| Classic PAT with read:packages | K3s | Retrieve private images |

The Kubernetes registry credential is stored in:

    Secret: ghcr-pull-secret
    Namespace: auto5g-edge
    Type: kubernetes.io/dockerconfigjson

Only the Secret name is referenced by the Helm values.

The credential itself is not stored in the Git
repository.

The token must be rotated when required and revoked
when the laboratory environment is dismantled.

## 14. GitOps Architecture

```mermaid
flowchart TD
    DEV["Developer"] --> GIT["GitHub Repository"]
    GIT --> CI["GitHub Actions"]
    CI --> TEST["Tests and Smoke Test"]
    TEST --> BUILD["Validated Docker Image"]
    BUILD --> GHCR["Private GHCR"]

    GIT --> ARGO["Argo CD"]
    ARGO --> CORE["free5GC Application"]
    ARGO --> EDGE["Edge Application"]

    GHCR -->|Authenticated image pull| POD["Edge Pod"]
    EDGE -->|Helm manifests| POD
    SECRET["Registry Secret"] --> POD
```

GitHub Actions validates and publishes the container
image.

The desired image digest is maintained in the
environment-specific Helm values.

Argo CD retrieves the approved configuration from
GitHub and reconciles the Kubernetes resources.

K3s retrieves the required container image from GHCR
using the namespace-scoped registry Secret.

Image publication does not automatically update the
pinned deployment digest.

A Git configuration update and controlled
synchronization are required to deploy a new version.

## 15. Argo CD Applications

The laboratory uses one Argo CD instance to manage
two independent applications.

| Parameter | free5GC | Edge |
|---|---|---|
| Application name | free5gc | auto5g-edge |
| Namespace | free5gc | auto5g-edge |
| Git revision | main | main |
| Manifest type | Helm | Helm |
| Synchronization | Manual | Manual |

The Edge Application manifest is stored in:

    gitops/applications/auto5g-edge-baseline.yaml

Chart path:

    edge/helm

Environment values path relative to the chart:

    ../../gitops/environments/baseline/edge-values.yaml

The Application uses annotation-based resource
tracking as observed in the deployed resources.

Manual synchronization is retained to control
deployment timing during integration experiments.

## 16. Migration from Manual Helm to Argo CD

The existing Edge Deployment and Service were
initially installed using Helm.

The migration procedure consisted of:

1. Publishing the Edge image to GHCR.
2. Creating the private registry Secret.
3. Validating the published image using a temporary Pod.
4. Adding Helm digest and imagePullSecrets support.
5. Defining the dedicated Argo CD Application.
6. Reviewing desired and live resource differences.
7. Synchronizing without Force, Replace or Prune.
8. Verifying the resulting image and resource identity.

The existing Service was not deleted.

Its original ClusterIP and UID were preserved:

    ClusterIP: 10.43.250.218
    UID: d49e9012-b3e6-4e44-b832-6e19a7be55c7

The previous Helm release record remains present.

Subsequent management of these resources must be
performed through Argo CD rather than independent
Helm upgrades or uninstallation.

## 17. Validated Final Deployment

The final GitOps configuration was synchronized at:

    be42135dc5ed68bf4ff97ed56455a61914f8fd61

Observed deployment results on 17 December 2026:

| Resource | Observed state |
|---|---|
| free5gc Application | Synced / Healthy |
| auto5g-edge Application | Synced / Healthy |
| free5GC Pods | 12/12 Ready |
| Edge Pod | 1/1 Ready |
| Edge Pod IP | 10.42.0.127 |
| Edge container restarts | 0 |
| Edge Service IP | 10.43.250.218 |
| Edge health endpoint | HTTP 200 |
| Running image digest | Matches validated image |

Pod IP addresses and Pod names are runtime observations
and can change after future deployments.

## 18. Functional Validation

Two principal successful experiments establish the
functional baseline.

### 18.1 Two-Vehicle Integration

The synchronized two-vehicle experiment validated:

- Two simultaneous baseline PDU sessions.
- Source-bound application connectivity.
- Telemetry and safety position transmission.
- Collision risk detection.
- SLOW_DOWN and RESUME command delivery.
- Command reception and completion acknowledgements.
- Controlled vehicle shutdown and routing cleanup.

The last recorded agent checkpoints reported 2,046
successful telemetry and safety position requests
with no recorded errors during that successful run.

Two commands and four acknowledgements were validated.

This experiment used the manually deployed Edge
application and the locally tested synchronization
variant.

### 18.2 Post-GitOps Smoke Test

The registry-based Edge deployment was validated
through a single simulated vehicle.

Observed vehicle configuration:

| Parameter | Value |
|---|---|
| Vehicle | CAR-01 |
| UE IP | 10.61.0.10 |
| TUN interface | car01tun0 |
| Routing table | 2001 |
| Edge endpoint | 10.43.250.218:8000 |

The final recorded agent checkpoint reported:

- 451 successful telemetry requests.
- 451 successful safety position requests.
- Zero recorded telemetry errors.
- Zero recorded safety position errors.
- Approximately 225 seconds of successful traffic.

Both Argo CD applications remained healthy during
the supplied validation checks.

Controlled shutdown removed the vehicle processes,
TUN interface, policy routing configuration and
routing journal.

This test validates post-migration application
connectivity. It does not repeat the complete
two-vehicle collision scenario.

## 19. Baseline Limitations

The following limitations remain:

- Single baseline PDU session per vehicle.
- No independently enforced Safety network slice.
- No differentiated QoS performance validation.
- In-memory Edge application state.
- Single-node Kubernetes laboratory.
- Temporary virtualized infrastructure interruptions.
- Variable UE registration and PDU establishment times.
- Manual GitOps synchronization.
- Pending integration of the synchronization correction
  into PR #13.
- Final dashboard contribution not yet integrated.

The successful functional experiments do not establish
production-grade availability, deterministic latency
or guaranteed network performance.

## 20. Repository Integration Status

| Contribution | Status |
|---|---|
| Edge application — PR #14 | Merged |
| Helm and GHCR workflow — PR #16 | Merged |
| Edge Argo CD integration — PR #17 | Merged |
| UERANSIM vehicle integration — PR #13 | Open |
| Vehicle startup synchronization | Validated locally |
| Final dashboard — PR #11 | Pending separate review |

PR #13 was last reviewed at commit a4d6b62.

The tested vehicle integration must not be described
as fully merged into main until the remaining review
and synchronization correction are completed.

## 21. Transition to Phase 7

Phase 6 provides a validated application and network
communication baseline.

Phase 7 will extend this baseline through:

- Independent Telemetry and Safety network slices.
- Distinct S-NSSAI configurations.
- Distinct DNN configurations.
- Separate PDU sessions.
- Dedicated UE source addresses.
- Application traffic separation.
- Validation of slice-specific connectivity.

QoS enforcement and comparative performance
measurements will be addressed after functional
slice separation.

## 22. Conclusion

Phase 6 establishes the integration between simulated
vehicles, the 5G Standalone network, the Edge
application and the DevOps deployment architecture.

The application successfully exchanged vehicle traffic
through free5GC and UERANSIM.

Collision avoidance behavior was demonstrated during
the synchronized two-vehicle experiment.

The Edge application was subsequently migrated to
an authenticated, digest-pinned container delivery
architecture managed through Argo CD.

Post-migration functional validation confirmed
continued application connectivity through the
existing 5G user plane.

The remaining repository integration and documentation
activities must be finalized before formal closure.
