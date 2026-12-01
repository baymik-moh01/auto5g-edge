# Auto5G Edge — Baseline V1

## Objective

Establish a functional private 5G network before
introducing multiple slices and QoS enforcement.

## Network configuration

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| TAC | 000001 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| UE IP pool | 10.61.0.0/16 |
| UPF count | 1 |
| Multus | Disabled |

Both safety and telemetry application traffic will
use the same baseline slice.

## Network interfaces

| Interface | Configuration |
|---|---|
| N2 | AMF SCTP NodePort 31412 |
| N3 | Dynamic UPF Pod IP, UDP 2152 |
| N4 | UPF headless Service, UDP 8805 |
| N6 | UPF eth0 with NAT |
| SBI | Internal Kubernetes Services |

The proposed external N2 endpoint is
192.168.56.10:31412.

The N3 endpoint will be determined after deployment.

Actual connectivity must be verified during integration.

## UPF configuration

- GTP-U forwarder: gtp5g
- Dynamic Pod IP configuration
- NET_ADMIN capability
- IPv4 forwarding enabled
- NAT for 10.61.0.0/16
- Single UPF replica

The SMF wrapper resolves the UPF Pod address using
the headless Service at startup.

Recovery after UPF Pod IP changes requires runtime testing.

## MongoDB

- StatefulSet with one replica
- MongoDB version 7.0.9
- Persistent storage: 6Gi
- StorageClass: local-path
- Access mode: ReadWriteOnce
- Internal Service: mongodb:27017

The upstream MicroK8s static PersistentVolume is disabled.

## WebUI

- Service name: webui-service
- Service type: ClusterIP
- Port: 5000

Administrative access will use port forwarding
and, when necessary, an SSH tunnel.

## Resource configuration

Regular container resource totals:

- CPU requests: 2050m
- CPU limits: 3850m
- Memory requests: 2304Mi
- Memory limits: 4352Mi

These values exclude init-container requirements,
Kubernetes infrastructure and future Edge services.

## Security limitations

This configuration is intended for an isolated laboratory.

- SBI communication uses HTTP.
- MongoDB authentication is disabled.
- Upstream demonstration certificates are retained.
- Real subscriber authentication parameters must
  remain outside the Git repository.

This baseline is not production-ready.
