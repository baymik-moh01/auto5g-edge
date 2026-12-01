# SMF — Session Management Function

## 1. Objective

Configure the SMF to manage PDU sessions and control
the single UPF used in the baseline architecture.

## 2. Configuration parameters

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| UE IP pool | 10.61.0.0/16 |
| UPF count | 1 |
| Multus | Disabled |
| Image version | v4.2.2 |

## 3. Upstream chart modifications

The original upstream SMF chart was adapted using
the provided single-UPF configuration.

Modified files:

- charts/free5gc-smf/templates/smf-configmap.yaml
- charts/free5gc-smf/values.yaml

The default SMF ConfigMap template was replaced
with smf-configmap-single-upf.yaml.

The default values were replaced with
single-upf-values.yaml.

The SMF image version was aligned from v4.1.0
to v4.2.2.

These paths are relative to 5g-core/helm/free5gc/.

## 4. User plane topology

The baseline contains two logical user plane nodes:

- gNB1: Access Network node.
- UPF: User Plane Function.

The topology defines a single link between gNB1
and UPF.

The SMF configuration includes the telemetry slice,
the telemetry DNN and the corresponding UE address pool.

## 5. PFCP communication

The SMF communicates with the UPF through N4.

- Protocol: PFCP over UDP
- Port: 8805
- UPF headless Service:
  free5gc-free5gc-upf-upf-service

The SMF startup wrapper resolves the UPF address
using Kubernetes DNS.

The UPF Pod IP is determined dynamically rather
than configured as a fixed address.

Recovery after UPF Pod recreation must be tested,
because its IP address may change.

## 6. UE routing configuration

The baseline uses an empty ueRoutingInfo mapping.

No additional intermediate or PDU session anchor
UPF is configured.

## 7. Resource allocation

| Resource | Request | Limit |
|---|---|---|
| CPU | 100m | 200m |
| Memory | 128Mi | 256Mi |

## 8. Validation

Render the baseline Helm chart and inspect:

free5gc-free5gc-smf-configmap

Verify:

- PLMN consistency.
- Slice consistency.
- DNN consistency.
- UE address pool.
- Single-UPF topology.
- UPF Service reference.
- PFCP configuration.
- Embedded YAML syntax.

## 9. Validation results

SMF static configuration validation: 12/12 passed.

Cross-component consistency with AMF and UPF: PASS.

Kubernetes API validation: PASS.

## 10. Remaining runtime tests

- SMF Pod startup.
- NRF registration.
- UPF DNS resolution.
- PFCP association.
- PDU session establishment.
- UE IP allocation.
- Recovery after UPF recreation.
