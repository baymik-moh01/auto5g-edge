# Auto5G Edge — Phase 4 Deployment Architecture

## 1. Objective

Deploy the free5GC Baseline V1 on Kubernetes using GitOps.

The architecture prepares the integration of two simulated
autonomous vehicles using UERANSIM and the Telemetry slice.

## 2. Physical infrastructure

| Component | Configuration |
|---|---|
| Host OS | Windows 11 |
| Host CPU | Intel Core i7-11850H |
| Host RAM | 32 GiB |
| Hypervisor | VirtualBox |
| Development environment | WSL2 Ubuntu |
| VM1 name | 5g-core |
| VM1 IP | 192.168.56.10 |
| VM1 CPU | 4 vCPUs |
| VM1 RAM | 12 GiB allocated |
| VM2 IP | 192.168.56.20 |
| VM2 RAM | 3 GiB |

VM1 hosts Kubernetes, Argo CD and free5GC.

VM2 is reserved for UERANSIM and vehicle simulation.
It remains switched off during Phase 4 closure.

## 3. Software stack

| Technology | Version |
|---|---|
| Ubuntu Server | 24.04.3 LTS |
| Linux kernel | 6.8.0-151-generic |
| K3s | v1.34.13+k3s1 |
| containerd | 2.2.10-k3s1 |
| Helm | 3.19.0 |
| Argo CD | v3.6.3 |
| free5GC baseline | v4.2.2 |
| gtp5g | 0.9.16 |
| MongoDB | 7.0.9 |
| Storage | local-path |
| CNI | Flannel |
| CI | GitHub Actions |

## 4. Overall deployment architecture

```mermaid
flowchart TB
    DEV["WSL2 Development"]
    GH["GitHub Repository"]
    CI["GitHub Actions CI"]

    DEV -->|Git push and PR| GH
    GH --> CI

    subgraph VM1["VM1 - 192.168.56.10"]
        subgraph K3S["K3s Cluster"]
            ARGO["Argo CD - 7 Pods"]

            subgraph CORE["free5gc Namespace"]
                CP["5G Control Plane"]
                UPF["UPF"]
                DB["MongoDB"]
                UI["WebUI"]
                PVC["6 GiB PVC"]

                CP --> DB
                UI --> DB
                DB --> PVC
                CP -->|N4 PFCP| UPF
            end

            ARGO --> CORE
        end
    end

    GH -->|Read-only Git access| ARGO

    subgraph VM2["VM2 - Future Integration"]
        UE1["CAR01"]
        UE2["CAR02"]
        GNB["UERANSIM gNB"]

        UE1 --- GNB
        UE2 --- GNB
    end

    GNB -.->|N2 SCTP| CP
    GNB -.->|N3 GTP-U| UPF
```

Dashed connections represent pending runtime integration.

## 5. Kubernetes architecture

The deployment uses a single-node K3s cluster.

| Namespace | Ready pods at final verification |
|---|---:|
| kube-system | 3/3 |
| argocd | 7/7 |
| free5gc | 12/12 |
| Total | 22/22 |

### Network configuration

| Parameter | Value |
|---|---|
| Node IP | 192.168.56.10 |
| Pod CIDR | 10.42.0.0/16 |
| Service CIDR | 10.43.0.0/16 |
| Node Pod subnet | 10.42.0.0/24 |
| Host-only network | 192.168.56.0/24 |
| Telemetry UE pool | 10.61.0.0/16 |

A persistent source NAT exemption preserves Pod
source addresses for traffic towards VM2.

The infrastructure routing was prepared in Phase 1.
Actual UERANSIM N2 and N3 communication remains untested.

## 6. GitOps architecture

```mermaid
flowchart LR
    A["Local changes"]
    B["Feature branch"]
    C["Pull request"]
    D["CI validation"]
    E["Main branch"]
    F["Argo CD comparison"]
    G{"Manifest drift?"}
    H["Manual sync"]
    I["Synced resources"]

    A --> B --> C --> D
    D -->|Passed and reviewed| E
    E --> F --> G
    G -->|Yes| H --> I
    G -->|No| I
```

### Argo CD configuration

| Parameter | Value |
|---|---|
| Application | free5gc |
| Application namespace | argocd |
| Destination namespace | free5gc |
| Target revision | main |
| Chart path | 5g-core/helm/free5gc |
| Release name | free5gc |
| Synchronization | Manual |
| Managed resources | 57 |

Baseline values:

gitops/environments/baseline/values.yaml

Application manifest:

gitops/applications/free5gc-baseline.yaml

Repository access uses a dedicated read-only SSH deploy key.
The private deploy key is not stored in Git.

### Managed resources

| Resource | Count |
|---|---:|
| ConfigMap | 13 |
| Deployment | 11 |
| NetworkPolicy | 1 |
| PodDisruptionBudget | 1 |
| Secret | 14 |
| Service | 15 |
| ServiceAccount | 1 |
| StatefulSet | 1 |
| Total | 57 |

Final verification on December 5, 2026 at 17:51 UTC:

- Application: Synced and Healthy.
- Managed resources synchronized: 57/57.
- Compared revision: c66423b.
- Last synchronization: c5f989f.
- Last synchronization operation: Succeeded.

PR 9 changed documentation only and required no redeployment.

## 7. free5GC network functions

| Function | Responsibility |
|---|---|
| AMF | Registration and mobility management |
| AUSF | Subscriber authentication |
| NRF | NF registration and discovery |
| NSSF | Network slice selection |
| SMF | PDU session management |
| UPF | User-plane packet forwarding |
| PCF | Policy control |
| UDM | Subscriber data management |
| UDR | Subscriber data repository access |
| CHF | Charging management |
| WebUI | Subscriber administration |
| MongoDB | Persistent application data |

One instance of each deployed component is used.

This is a laboratory deployment, not a
production high-availability architecture.

## 8. Network interfaces

```mermaid
flowchart LR
    UE["CAR01 and CAR02"]
    GNB["UERANSIM gNB"]
    NP["AMF NodePort 31412"]
    AMF["AMF 10.42.0.24"]
    SMF["SMF 10.42.0.23"]
    UPF["UPF 10.42.0.27"]
    DN["Future Edge Data Network"]

    UE --- GNB
    GNB -.->|N2 SCTP| NP
    NP -->|38412 SCTP| AMF
    AMF -->|SBI| SMF
    SMF <-->|N4 PFCP 8805 UDP| UPF
    GNB -.->|N3 GTP-U 2152 UDP| UPF
    UPF -.->|N6 IP traffic| DN
```

| Interface | Endpoint | Protocol |
|---|---|---|
| N2 external | 192.168.56.10:31412 | SCTP |
| N2 internal | 10.42.0.24:38412 | SCTP |
| N4 SMF | 10.42.0.23:8805 | UDP/PFCP |
| N4 UPF | 10.42.0.27:8805 | UDP/PFCP |
| N3 UPF | 10.42.0.27:2152 | UDP/GTP-U |
| N6 | Future Edge network | IP |

Pod addresses are dynamic and must be rechecked
before integration.

The AMF EndpointSlice and SCTP listener were validated.
The SMF and UPF UDP sockets were validated.

Initial PFCP association was established successfully
at 11:13:19 UTC on December 5, 2026.

Current PFCP communication after infrastructure
interruptions has not been independently verified.

## 9. Baseline V1 network slice

| Parameter | Value |
|---|---|
| Slice | Telemetry |
| MCC | 001 |
| MNC | 01 |
| TAC | 000001 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| PDU session type | IPv4 |
| UE pool | 10.61.0.0/16 |
| Default 5QI | 9 |
| Address allocation | Dynamic |

The NSSF configuration was corrected to contain
only the intended baseline Telemetry slice.

Baseline V2 will introduce the Safety slice.
Differentiated QoS enforcement is planned for V3.

## 10. Subscriber architecture

```mermaid
flowchart TB
    ADMIN["Group 1"]
    WEB["free5GC WebUI"]
    DB["MongoDB"]
    FILES["Private UE YAML files"]
    G2["Group 2 - UERANSIM"]
    CORE["5G Core"]

    ADMIN -->|Provision| WEB
    WEB --> DB
    ADMIN -->|Generate credentials| FILES
    FILES -->|Private handover| G2
    G2 -.->|Future authentication| CORE
    DB --> CORE
```

| Vehicle | SUPI |
|---|---|
| CAR01 | imsi-001010000000001 |
| CAR02 | imsi-001010000000002 |

Both subscribers are provisioned with 5G-AKA
authentication and OPc-based configuration.

Private UE configuration validation: 35/35 passed.

The private configurations have been sent to Group 2.
Receipt confirmation remains pending.

Authentication secrets are stored outside Git.

Exact equality between MongoDB credentials and private
UE credentials has not been independently verified.

Runtime authentication remains pending.

See the [integration contract](../../contracts/baseline-v1-integration.md).

## 11. Persistent storage

| Parameter | Value |
|---|---|
| StatefulSet | mongodb |
| PVC | datadir-mongodb-0 |
| StorageClass | local-path |
| Capacity | 6 GiB |
| Access mode | ReadWriteOnce |
| Reclaim policy | Delete |
| Final observed status | Bound |

The volume identity remained unchanged during
the observed deployment and recovery events.

Subscriber records are application data and
are not managed directly as GitOps manifests.

Database backup and restore testing remains outside
the completed Phase 4 validation scope.

## 12. Administration access

Argo CD and free5GC WebUI use internal ClusterIP services.
Administrative access is provided through SSH tunnels.

```mermaid
flowchart LR
    B["Windows Browser"]
    T["Local SSH Tunnel"]
    VM["VM1 SSH Server"]
    UI["Internal WebUI Service"]

    B --> T
    T -->|Encrypted SSH transport| VM
    VM -->|Internal HTTP| UI
```

The WebUI is accessed through 127.0.0.1:5501.
No public WebUI NodePort is required.

Laboratory security limitations include default
WebUI credentials and unauthenticated MongoDB access.

## 13. Infrastructure limitations

The VirtualBox environment experiences intermittent:

- Kernel soft lockups.
- CPU scheduling pressure.
- Clocksource anomalies.
- Kubernetes API timeouts.
- Container runtime responsiveness failures.
- NodeNotReady events.

The Windows hypervisor and VirtualBox NEM interaction
is a suspected contributing factor.

The definitive root cause has not been established.

Existing Windows, VirtualBox and VM configurations
are intentionally preserved.

Functional integration may proceed during responsive
periods. Reliable QoS benchmarking requires stable
infrastructure.

## 14. Deployment status

Completed deployment scope:

- free5GC Baseline V1 deployment.
- Argo CD GitOps management.
- Kubernetes resource validation.
- NRF registration inventory validation.
- Initial PFCP association.
- Subscriber provisioning and static validation.
- Integration contract and private handover.

Remaining runtime integration:

- gNB NG Setup.
- UE 5G-AKA authentication.
- UE registration.
- IPv4 PDU session establishment.
- End-to-end connectivity.
- Vehicle and Edge communication.
- Safety slice deployment.
- QoS enforcement and benchmarking.

Phase 4 deployment is conditionally accepted
for functional integration.
