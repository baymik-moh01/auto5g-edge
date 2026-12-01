# NSSF — Network Slice Selection Function

## 1. Objective

The NSSF supports network slice selection
within the private 5G Core.

Baseline V1 prepares the network for the future
multi-slice experiments.

## 2. Configuration

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| TAC | 000001 |
| SST | 1 |
| SD | 000001 |
| Access type | 3GPP_ACCESS |
| SBI port | 8080 |

## 3. Implementation

The NSSF configuration aligns:

- supportedPlmnList
- supportedNssaiInPlmnList
- taList
- supportedSnssaiList

The initial amfList is empty.

Its runtime behavior must be verified after
network function registration.

The configuration is maintained in:

gitops/environments/baseline/values.yaml

The upstream NSSF templates remain unchanged.

## 4. Experimental evolution

### Baseline V1

Telemetry slice:

- SST: 1
- SD: 000001
- DNN: auto5g-telemetry

Safety and telemetry traffic share this slice.

### Future V2 and V3

An additional safety slice is planned:

- SST: 2
- SD: 000002
- DNN: auto5g-safety

The safety slice is not enabled in Baseline V1.

## 5. Resources

- CPU request: 100m
- CPU limit: 200m
- Memory request: 128Mi
- Memory limit: 256Mi

## 6. Validation

Inspect the generated ConfigMap:

free5gc-free5gc-nssf-configmap

Verify supported PLMN, tracking area and S-NSSAI.

Verify consistency with AMF and SMF.

NSSF static configuration validation: PASS.

## 7. Remaining runtime tests

- NSSF startup.
- NRF registration.
- Network slice selection.
- AMF association and availability.
- Subscriber access to the configured slice.
- Future multi-slice integration.

Network slicing alone does not demonstrate
QoS enforcement or performance isolation.
