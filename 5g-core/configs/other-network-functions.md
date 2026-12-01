# Additional 5G Core Network Functions

## 1. Overview

The remaining network functions are enabled
to provide the complete baseline control plane.

Their upstream templates and relevant default
configuration are retained.

## 2. UDM — Unified Data Management

Responsibilities:

- Subscriber identity management.
- Authentication-related subscriber information.
- Subscription management.
- Interaction with AUSF and UDR.

Configuration:

- SBI port: 8080
- NRF: http://nrf-nnrf:8000
- Image version: v4.2.2
- Replicas: 1

Rendered ConfigMap:

free5gc-free5gc-udm-configmap

Upstream demonstration cryptographic configuration
is retained for isolated laboratory use only.

## 3. UDR — Unified Data Repository

Responsibilities:

- Store subscriber-related data.
- Provide subscription and policy information.
- Interact with MongoDB.

Configuration:

- SBI port: 8080
- NRF: http://nrf-nnrf:8000
- Database: free5gc
- Database URI: mongodb://mongodb:27017
- Image version: v4.2.2
- Replicas: 1

Rendered ConfigMap:

free5gc-free5gc-udr-configmap

## 4. PCF — Policy Control Function

Responsibilities:

- Provide policy control.
- Support session-related policy decisions.
- Participate in future QoS policy experiments.

Configuration:

- SBI port: 8080
- NRF: http://nrf-nnrf:8000
- Database: free5gc
- Database URI: mongodb://mongodb:27017
- Image version: v4.2.2
- Replicas: 1

Rendered ConfigMap:

free5gc-free5gc-pcf-configmap

Experimental QoS enforcement is not yet implemented.

## 5. CHF — Charging Function

Responsibilities:

- Support charging-related operations.
- Collect and manage charging information.

Configuration:

- SBI port: 8080
- NRF: http://nrf-nnrf:8000
- Database: free5gc
- Database URI: mongodb://mongodb:27017
- Image version: v4.2.2
- Replicas: 1

Rendered ConfigMap:

free5gc-free5gc-chf-configmap

The upstream charging communication with WebUI
is retained.

Associated internal Services:

- webui-ncgf: TCP 2121
- webui-nbiling: TCP 2122

Actual charging communication remains untested.

## 6. Resource allocation

Each of these four network functions uses:

| Resource | Request | Limit |
|---|---|---|
| CPU | 100m | 200m |
| Memory | 128Mi | 256Mi |

## 7. Disabled components

The following optional components are disabled:

- N3IWF
- NEF
- DBPython

Additional intermediate and PDU session anchor
UPFs are not deployed in Baseline V1.

These components are not required for the
initial simulated vehicle use case.

## 8. Validation

The enabled workloads, ConfigMaps and Services
were rendered and accepted during the
Kubernetes server-side dry run.

## 9. Remaining runtime tests

- Pod startup and readiness.
- NRF registration.
- Internal Service discovery.
- MongoDB connectivity where required.
- Subscriber authentication and data retrieval.
- Policy control during PDU session establishment.

No runtime functionality is claimed at this stage.
