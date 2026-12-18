# Phase 7 — Network Slicing and QoS Architecture

## 1. Purpose

Phase 7 introduces network slicing and differentiated
N6 uplink QoS enforcement into Auto5G Edge.

## 2. Deployment Architecture

| Component | VM1 — 5g-core | VM2 — 5g-ran |
|---|---|---|
| Host-only IP | 192.168.56.10 | 192.168.56.20 |
| OS | Ubuntu Server 24.04 | Ubuntu Server 24.04 |
| Platform | K3s | Linux |
| Services | free5GC, Edge, Argo CD | UERANSIM, Python agents |
| Resources | 4 vCPU, 12 GB RAM | 2 vCPU, 3 GB RAM |

## 3. Logical Architecture

```mermaid
flowchart LR
    subgraph RAN["VM2 — RAN"]
        C1["CAR-01 Agent"] --> U1["UE-01"]
        C2["CAR-02 Agent"] --> U2["UE-02"]
        U1 --> GNB["UERANSIM gNB"]
        U2 --> GNB
    end

    subgraph CORE["VM1 — K3s"]
        AMF["AMF"]
        NSSF["NSSF"]
        SMF["SMF"]
        UPF["Shared UPF"]
        QOS["N6 QoS Enforcement"]
        EDGE["FastAPI Edge"]

        AMF --> NSSF
        AMF --> SMF
        SMF <-->|N4 PFCP| UPF
        UPF --> QOS
        QOS -->|N6| EDGE
    end

    GNB <-->|N2 SCTP| AMF
    GNB <-->|N3 GTP-U| UPF
```

## 4. Architecture Evolution

### V1 — Baseline

```mermaid
flowchart LR
    S["Safety traffic"] --> P["Shared PDU session"]
    T["Telemetry traffic"] --> P
    P --> U["Shared UPF"]
    U --> E["Edge"]
```

### V2 — Network Slicing

```mermaid
flowchart LR
    S["Safety traffic"] --> PS["Safety PDU session"]
    T["Telemetry traffic"] --> PT["Telemetry PDU session"]
    PS --> U["Shared UPF"]
    PT --> U
    U --> E["Edge"]
```

### V3 — Network Slicing and QoS

```mermaid
flowchart LR
    S["Safety PDU"] --> U["Shared UPF"]
    T["Telemetry PDU"] --> U
    U --> M["Packet marking"]
    M --> CS["Safety HTB class"]
    M --> CT["Telemetry HTB class"]
    CS --> E["Edge"]
    CT --> E["Edge"]
```

## 5. Slice Configuration

| Parameter | Safety | Telemetry |
|---|---|---|
| SST | 2 | 1 |
| SD | 000002 | 000001 |
| DNN | auto5g-safety | auto5g-telemetry |
| UE subnet | 10.60.0.0/16 | 10.61.0.0/16 |

## 6. Network Function Responsibilities

| Function | Phase 7 role |
|---|---|
| AMF | Registration and supported slices |
| NSSF | Slice selection |
| SMF | PDU session management and UPF selection |
| UPF | Forwarding, NAT and QoS enforcement |
| UDM/UDR | Subscriber information |
| AUSF | Authentication |
| PCF | Subscriber policies |
| NRF | Service discovery |
| MongoDB | Subscriber and policy data storage |

## 7. Interface Mapping

| Interface | Protocol | Implementation |
|---|---|---|
| N2 | SCTP | AMF NodePort 31412 |
| N3 | GTP-U | UPF user-plane connectivity |
| N4 | PFCP | SMF to UPF UDP 8805 |
| N6 | IP | UPF eth0 towards the data network |
| SBI | HTTP-based | Internal Kubernetes services |

## 8. QoS Hierarchy

```mermaid
flowchart TD
    R["Root HTB 1:1 — 1 Gbps"]
    R --> B["UE bottleneck 1:10 — 10 Mbps"]
    R --> D["Default 1:99 — 990 Mbps"]
    B --> S["Safety 1:11 — 4 Mbps, priority 0"]
    B --> T["Telemetry 1:12 — 6 Mbps, priority 1"]
    S --> QS["FQ-CoDel"]
    T --> QT["FQ-CoDel"]
```

Both UE traffic classes have a ceiling of 10 Mbps.

Packet classification is based on original UE
source subnets before source NAT.

## 9. GitOps Architecture

```mermaid
flowchart LR
    G["GitHub"] --> CI["GitHub Actions"]
    CI --> V["Helm and Python Validation"]
    G --> A["Argo CD"]
    A --> H["Helm V2 + V3 Overlay"]
    H --> K["K3s UPF Deployment"]
    K --> Q["Automatic QoS Installation"]
```

## 10. Design Limitations

- One shared UPF for both slices.
- QoS enforcement on the N6 uplink.
- No radio-level resource scheduling.
- Performance benefits require controlled experiments.
