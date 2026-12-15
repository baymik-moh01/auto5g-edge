# Phase 5 — RAN and UE Integration Architecture

## 1. Purpose

Phase 5 extends the Kubernetes-based free5GC
deployment with a simulated Radio Access Network
and two independent vehicle User Equipments (UEs).

The objective is to establish a functional
end-to-end 5G Standalone baseline before
integrating the Edge application, network slicing
and QoS enforcement.

## 2. Deployment Topology

The infrastructure consists of two Ubuntu
Server 24.04 virtual machines.

| Component | VM1 — 5g-core | VM2 — 5g-ran |
|---|---|---|
| Host-only IP | 192.168.56.10 | 192.168.56.20 |
| Platform | K3s | Linux |
| Main software | free5GC v4.2.2 | UERANSIM v3.3.0 |
| Kernel | 6.8.0-155 | 6.8.0-151 |
| Responsibility | 5G Core | Simulated RAN and UEs |

VM1 hosts the control-plane network functions,
the UPF and the subscriber database.

VM2 hosts one simulated gNB and two independent
UE processes representing CAR-01 and CAR-02.

## 3. Logical Architecture

```mermaid
flowchart TD
    subgraph RAN["VM2 — Simulated RAN"]
        C1["CAR-01 / 10.61.0.1"]
        C2["CAR-02 / 10.61.0.2"]
        GNB["UERANSIM gNB"]
        C1 <-->|Simulated radio| GNB
        C2 <-->|Simulated radio| GNB
    end

    subgraph CORE["VM1 — Kubernetes / free5GC"]
        AMF["AMF"]
        SMF["SMF"]
        UPF["UPF / gtp5g"]
        AUSF["AUSF"]
        UDM["UDM"]
        UDR["UDR"]
        NRF["NRF"]
        PCF["PCF"]
        NSSF["NSSF"]
        CHF["CHF"]
        DB[("MongoDB")]

        AMF <-->|N11| SMF
        AMF <--> AUSF
        AUSF <--> UDM
        UDM <--> UDR
        UDR <--> DB
        AMF <--> NSSF
        SMF <--> PCF
        SMF <--> CHF
        SMF <-->|N4 / PFCP| UPF
        AMF <--> NRF
        SMF <--> NRF
    end

    GNB <-->|N2 / SCTP| AMF
    GNB <-->|N3 / GTP-U| UPF
    UPF <-->|N6| DN["Data Network / VM1"]
```

The diagram represents the main logical relationships.
It is not an exhaustive representation of all SBI communications.

## 4. Network Interfaces

| Interface | Endpoints | Protocol | Port |
|---|---|---|---|
| Simulated radio | UE to gNB | UDP | 4997 |
| N2 | gNB to AMF | NGAP/SCTP | 31412 (NodePort) |
| N3 | gNB to UPF | GTP-U/UDP | 2152 |
| N4 | SMF to UPF | PFCP/UDP | 8805 |
| N6 | UPF to Data Network | IP | N/A |

The N2 interface is exposed through Kubernetes
NodePort 31412, targeting the AMF SCTP listener.

The N3 interface uses direct routing between
VM2 and the UPF pod network.

## 5. Observed Runtime Addressing

| Component | Address |
|---|---|
| gNB NGAP | 192.168.56.20 |
| gNB GTP-U | 192.168.56.20 |
| AMF NodePort | 192.168.56.10:31412 |
| AMF pod | 10.42.0.95 |
| SMF pod | 10.42.0.101 |
| UPF pod | 10.42.0.97 |
| NRF service | 10.43.80.68:8000 |
| CAR-01 | 10.61.0.1 |
| CAR-02 | 10.61.0.2 |

Pod and UE addresses are runtime observations
from the December 15, 2026 validation session.
They must not be assumed permanent.

## 6. Baseline Slice Configuration

| Parameter | Value |
|---|---|
| PLMN | 001/01 |
| TAC | 1 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| PDU session type | IPv4 |
| UE address pool | 10.61.0.0/16 |

Both vehicles use the same baseline slice.

Each vehicle maintains an independent registration
context, PDU session and user-plane tunnel.

This configuration does not demonstrate
multi-slice isolation.

## 7. UE Routing

| Vehicle | Observed IP | TUN | Routing table |
|---|---|---|---|
| CAR-01 | 10.61.0.1 | uesimtun0 | rt_uesimtun0 |
| CAR-02 | 10.61.0.2 | uesimtun1 | rt_uesimtun1 |

Source-based policy routing separates the
traffic generated through the two UE interfaces.

VM2 maintains the following transport route:

    10.42.0.0/24 via 192.168.56.10

This route provides reachability to the
Kubernetes pod subnet.

VM1 forwarding and NAT exemptions preserve
the required N3 transport addressing.

## 8. User Plane Data Flow

1. A packet is generated through the UE TUN.
2. UERANSIM transfers it to the simulated gNB.
3. The gNB encapsulates the packet using GTP-U.
4. The UPF receives and decapsulates it.
5. The packet is forwarded toward the destination.
6. The response follows the reverse user-plane path.

Bidirectional connectivity was demonstrated
through ICMP responses, N3 captures and
UPF interface counter increments.

The final concurrent test achieved 120 successful
responses out of 120 transmitted ICMP requests.

## 9. Architectural Limitations

- The radio environment is simulated.
- Both UEs share one gNB, one slice and one UPF.
- The deployment is not highly available.
- Runtime pod addresses can change after restart.
- PCC rule application remains partially unresolved.
- Application-level communication, QoS enforcement
  and slicing isolation are outside this validation.

## 10. Conclusion

Phase 5 provides a functional single-slice
5G baseline supporting two simultaneous UEs.

It establishes the infrastructure foundation
required for Phase 6 Edge application integration.

The functional acceptance remains subject to
the limitations documented in the incident
and validation reports.
