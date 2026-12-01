# AUSF — Authentication Server Function

## 1. Objective

The AUSF participates in authenticating subscribers
when UEs register with the private 5G network.

It interacts with the AMF and UDM during
the authentication procedure.

## 2. Configuration

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| Group ID | ausfGroup001 |
| eapAkaSupiImsiPrefix | false |
| SBI port | 8080 |
| Image version | v4.2.2 |

## 3. Implementation

The plmnSupportList configuration was aligned
with the private Auto5G Edge PLMN.

The configuration is maintained in:

gitops/environments/baseline/values.yaml

The upstream AUSF templates remain unchanged.

## 4. Security

Real subscriber authentication parameters must
never be committed to Git.

Subscriber credentials will be provisioned during
the UERANSIM integration phase.

## 5. Resources

- CPU request: 100m
- CPU limit: 200m
- Memory request: 128Mi
- Memory limit: 256Mi

## 6. Validation

Inspect the rendered ConfigMap:

free5gc-free5gc-ausf-configmap

Verify the supported PLMN and authentication
configuration.

AUSF-specific static validation: PASS.

Cross-component PLMN consistency: PASS.

## 7. Remaining runtime tests

- AUSF startup and NRF registration.
- Communication with UDM.
- UE authentication.
- Rejection of invalid subscriber credentials.
