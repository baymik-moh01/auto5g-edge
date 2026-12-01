# Auto5G Edge Infrastructure

## Overview

This directory contains the installation scripts, network
configurations and documentation required to reproduce
the Auto5G Edge private 5G laboratory infrastructure.

## Infrastructure Architecture

```mermaid
flowchart TB
    Internet((Internet))

    subgraph Host["Windows 11 - VirtualBox"]
        subgraph Core["VM1 - 5g-core - 12 GB RAM"]
            NIC1["Host-only - 192.168.56.10"]
            FW["IP Forwarding + NAT Exception"]
            Kernel["Linux Kernel - gtp5g + SCTP"]

            subgraph K3s["K3s Cluster - Flannel"]
                DNS["CoreDNS"]
                Storage["Local-path Storage"]
                Metrics["Metrics Server"]
                Free5GC["free5GC - Planned"]
                Argo["Argo CD - Planned"]
                Edge["FastAPI - Planned"]
            end

            NIC1 --- FW
            FW --- K3s
            Kernel --- K3s
        end

        subgraph RAN["VM2 - 5g-ran - 3 GB RAM"]
            NIC2["Host-only - 192.168.56.20"]
            Route["Static Route - 10.42.0.0/24"]
            UE["UERANSIM - Planned"]
            Vehicles["Python Vehicles - Planned"]

            NIC2 --- Route
            Route --- UE
            UE --- Vehicles
        end

        NIC1 <-->|Host-only network| NIC2
    end

    Internet <-->|NAT - enp0s3| Core
    Internet <-->|NAT - enp0s3| RAN

    classDef ready fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef planned fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-dasharray:5 5

    class NIC1,NIC2,FW,Kernel,DNS,Storage,Metrics,Route ready
    class Free5GC,Argo,Edge,UE,Vehicles planned
```

Green components are implemented.
Blue components represent planned deployments.

## Virtual Machines

| Component | Core VM | RAN VM |
|---|---|---|
| Hostname | 5g-core | 5g-ran |
| OS | Ubuntu Server 24.04 LTS | Ubuntu Server 24.04 LTS |
| RAM | 12 GB | 3 GB |
| Host-only IP | 192.168.56.10 | 192.168.56.20 |
| Responsibility | Kubernetes, 5G Core, Edge | UERANSIM, vehicles |

## Network Addressing

| Network | CIDR |
|---|---|
| Host-only network | 192.168.56.0/24 |
| Kubernetes cluster Pod network | 10.42.0.0/16 |
| Core node Pod network | 10.42.0.0/24 |
| Kubernetes Service network | 10.43.0.0/16 |

Both virtual machines use:

- enp0s3: NAT for Internet connectivity.
- enp0s8: Host-only network for internal communication.

## Technology Stack

| Technology | Version or configuration |
|---|---|
| VirtualBox | 7.2.0 |
| Ubuntu Server | 24.04 LTS |
| Linux kernel (Core VM) | 6.8.0-151-generic |
| gtp5g | v0.9.16 |
| SCTP | Linux kernel module |
| K3s | v1.34.13+k3s1 |
| Containerd | 2.2.10-k3s1 |
| Helm | v3.19.0 |
| CNI | Flannel VXLAN |
| DNS | CoreDNS |
| Storage | Local-path provisioner |
| Kubernetes datastore | SQLite |

## Directory Structure

- [networking/](networking/README.md): Routing, NAT and IP forwarding.
- [gtp5g/](gtp5g/README.md): Kernel module installation.
- [k3s/](k3s/README.md): Kubernetes installation and configuration.

## Installation Workflow

```mermaid
flowchart TD
    A["Prepare Ubuntu Server VMs"]
    B["Configure VM Network Interfaces"]
    C["Enable IP Forwarding and Disable Core VM Swap"]
    D["Install gtp5g and SCTP"]
    E["Install K3s"]
    F["Install Helm"]
    G["Configure NAT Exception and Systemd"]
    H["Configure RAN Static Route"]
    I["Validate Infrastructure"]
    J["Prepare free5GC GitOps Deployment"]

    A --> B --> C --> D --> E --> F --> G --> H --> I --> J
```

Follow the installation instructions in each subdirectory.

## Validation Results

- [x] Inter-VM connectivity.
- [x] K3s node readiness.
- [x] CoreDNS and external DNS resolution.
- [x] HTTPS connectivity from Kubernetes Pods.
- [x] Bidirectional UDP communication.
- [x] Pod source IP and port preservation.
- [x] gtp5g and SCTP module loading.
- [x] Clean K3s shutdown and startup.
- [ ] Retest automatic networking service activation.
- [ ] Actual SCTP/NGAP communication.
- [ ] Actual GTP-U communication.
- [ ] Full automated installation on fresh VMs.

## Documentation

- [Infrastructure Validation Report](../docs/integration/infrastructure-validation.md)
- [Troubleshooting Guide](../docs/integration/troubleshooting.md)

## Current Status

The laboratory infrastructure has been installed and
validated manually.

The installation scripts are version-controlled and
have passed Bash syntax validation.

The infrastructure is ready for initial free5GC
deployment and protocol-level integration testing.

## Security

Never commit kubeconfig files, access tokens, SSH private
keys or subscriber credentials.

Installation scripts must be executed on the appropriate
Ubuntu Server VM, not on the WSL development environment.
