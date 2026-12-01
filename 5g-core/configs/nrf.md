# NRF — Network Repository Function

## 1. Objective

The NRF provides network function registration
and discovery within the 5G Core.

Network functions use the NRF to discover
the services provided by other network functions.

## 2. Configuration

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| Service | nrf-nnrf |
| SBI port | 8000 |
| SBI protocol | HTTP |
| Database | free5gc |
| Database URI | mongodb://mongodb:27017 |
| Image version | v4.2.2 |

## 3. Implementation

The DefaultPlmnId configuration was aligned with
the Auto5G Edge network.

The modification is maintained in:

gitops/environments/baseline/values.yaml

The upstream NRF templates remain unchanged.

The internal NRF endpoint is:

http://nrf-nnrf:8000

## 4. Resources

- CPU request: 100m
- CPU limit: 200m
- Memory request: 128Mi
- Memory limit: 256Mi

## 5. Validation

Inspect the generated ConfigMap:

free5gc-free5gc-nrf-configmap

Verify that DefaultPlmnId contains the correct
MCC and MNC values.

Verify database and Service configuration.

NRF-specific static validation: PASS.

Cross-component PLMN consistency: PASS.

## 6. Remaining runtime tests

- NRF startup.
- MongoDB connectivity.
- Network function registration.
- Network function discovery.
- Registration recovery after Pod restart.
