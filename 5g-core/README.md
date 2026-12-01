# Auto5G Edge — 5G Core

## Overview

The Auto5G Edge project implements a simulated private 5G
network for connected and autonomous vehicles.

The 5G Core is based on free5GC and is designed to run
on a single-node K3s Kubernetes cluster.

The project follows a GitOps deployment strategy using
GitHub Actions and Argo CD.

## Infrastructure

- VM1: 5G Core, Kubernetes and future Edge services
- VM1 IP: 192.168.56.10
- VM2: UERANSIM and simulated vehicles
- VM2 IP: 192.168.56.20
- Kubernetes: K3s v1.34.13+k3s1
- Pod network: 10.42.0.0/16
- Service network: 10.43.0.0/16
- StorageClass: local-path

## Network functions

| Function | Responsibility |
|---|---|
| AMF | Access and mobility management |
| SMF | PDU session management |
| UPF | User traffic forwarding |
| NRF | Network function registration and discovery |
| AUSF | Subscriber authentication |
| NSSF | Network slice selection |
| UDM | Subscriber identity and management |
| UDR | Subscriber data repository |
| PCF | Policy control |
| CHF | Charging functionality |
| MongoDB | Persistent data storage |
| WebUI | Subscriber administration |

## Experimental versions

### V1 - Baseline

- Single telemetry slice
- Single UPF
- No experimental QoS differentiation
- Safety and telemetry traffic share the same slice

### V2 - Network slicing

- Separate telemetry and safety slices
- Shared UPF
- No additional experimental QoS enforcement

### V3 - Network slicing and QoS

- Separate telemetry and safety slices
- Verified QoS enforcement
- Performance comparison under controlled traffic load

## Repository structure

- helm/: Customized free5GC Helm chart
- configs/: Additional configuration resources
- subscribers/: Subscriber provisioning documentation
- slicing/: Network slicing configuration
- qos/: QoS configuration and experiments

Environment-specific Helm values are maintained in
gitops/environments/.

## Current status

The V1 baseline configuration has passed static
configuration and Kubernetes API validation.

The 5G Core has not yet been deployed.

Deployment will be performed through Argo CD after
the CI pipeline is prepared.
