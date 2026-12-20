# Phase 9 — Final Integration Architecture

## 1. Objective

Phase 9 validates the complete Auto5G Edge architecture,
integrating the private 5G network, simulated vehicles,
network slicing, QoS enforcement and live visualization.

## 2. Deployment topology

| Component | Environment |
|---|---|
| Hypervisor | Microsoft Hyper-V |
| Operating system | Ubuntu Server 24.04 LTS |
| Core VM | 5g-core — 192.168.56.10 |
| RAN VM | 5g-ran — 192.168.56.20 |
| Kubernetes | K3s |
| 5G Core | free5GC v4.2.2 |
| RAN simulator | UERANSIM v3.3.0 |
| Edge application | FastAPI |
| Vehicle simulation | Python agents |
| Dashboard | HTML, CSS and JavaScript |
| CI | GitHub Actions |
| GitOps | Argo CD |

## 3. End-to-end architecture

```mermaid
flowchart LR
    C1[CAR-01 Python Agent]
    C2[CAR-02 Python Agent]
    U1[UE 1]
    U2[UE 2]
    G[gNB]
    AMF[AMF]
    SMF[SMF]
    UPF[UPF]
    EDGE[FastAPI Edge]
    UI[Live Dashboard]

    C1 <--> U1
    C2 <--> U2
    U1 <--> G
    U2 <--> G
    G <-->|N2 SCTP| AMF
    AMF <-->|N11| SMF
    SMF <-->|N4 PFCP| UPF
    G <-->|N3 GTP-U| UPF
    UPF <-->|N6| EDGE
    EDGE <--> UI
```

## 4. Network slicing and QoS

The final deployment uses the slicing-qos configuration.

| Traffic | Subnet | HTB class | Rate | Priority |
|---|---|---|---|---|
| Safety | 10.60.0.0/16 | 1:11 | 4 Mbps | 0 |
| Telemetry | 10.61.0.0/16 | 1:12 | 6 Mbps | 1 |

Both classes share a controlled 10 Mbps bottleneck
and can borrow available bandwidth up to that ceiling.

Each vehicle establishes two independent PDU sessions.

Source-based policy routing binds application traffic
to its corresponding UE tunnel and prevents fallback
through the default network interface.

## 5. Edge and dashboard integration

The FastAPI application receives vehicle telemetry and
safety position updates, predicts intersection conflicts,
and generates safety commands.

The dashboard is served directly by the Edge application.

It retrieves live vehicle states and command events
through the Edge REST API.

No additional dashboard container or Argo CD application
is required.

## 6. Access architecture

The Edge application is exposed internally through
a Kubernetes ClusterIP Service.

During the demonstration, an SSH local port-forward
provides browser access through localhost:8090.

## 7. Scope

The architecture is an experimental private 5G
environment using simulated vehicles and radio access.

It does not establish production automotive safety
certification or universal URLLC guarantees.
