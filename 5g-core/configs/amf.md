# AMF — Access and Mobility Management Function

## 1. Objective

Configure the AMF to support UE registration and
mobility management in the Auto5G Edge private network.

The AMF communicates with the UERANSIM gNB through
the N2 interface using NGAP over SCTP.

## 2. Configuration parameters

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| TAC | 000001 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| Full network name | Auto5G Edge |
| Short network name | Auto5G |
| Multus | Disabled |
| Replicas | 1 |

MCC, MNC, TAC and SD must preserve their required
string representation in free5GC configuration.

## 3. Configuration implementation

The AMF configuration is overridden through:

gitops/environments/baseline/values.yaml

The upstream AMF template remains unchanged.

The configuration aligns the following sections:

- servedGuamiList
- supportTaiList
- plmnSupportList
- supportDnnList
- networkName

The original upstream security algorithms,
timers and service configuration are preserved.

## 4. Network interfaces

### N2 interface

The AMF N2 interface is exposed using a Kubernetes
NodePort Service.

- Protocol: SCTP
- Service port: 38412
- NodePort: 31412
- Proposed external endpoint: 192.168.56.10:31412

The UERANSIM gNB will use this endpoint to connect
to the AMF from VM2.

Actual NGAP connectivity has not yet been tested.

### Service-Based Interface

The AMF communicates with other network functions
through internal Kubernetes Services.

- SBI port: 8080
- NRF endpoint: http://nrf-nnrf:8000

## 5. Resource allocation

| Resource | Request | Limit |
|---|---|---|
| CPU | 150m | 300m |
| Memory | 128Mi | 256Mi |

## 6. Validation procedure

From the repository root, render the chart:

    helm template free5gc ./5g-core/helm/free5gc \
      --namespace free5gc \
      --skip-tests \
      -f gitops/environments/baseline/values.yaml \
      > /tmp/auto5g-rendered-baseline.yaml

Inspect the generated AMF ConfigMap:

free5gc-free5gc-amf-configmap

Verify the PLMN, TAC, supported slice, DNN,
network name and N2 Service configuration.

Do not commit rendered manifests because they
contain upstream demonstration TLS Secrets.

## 7. Validation results

AMF static configuration validation: 7/7 passed.

Kubernetes API validation: PASS.

## 8. Remaining runtime tests

- AMF Pod startup.
- Registration with NRF.
- NGAP connection with the UERANSIM gNB.
- UE registration.
- Subscriber authentication.
- PDU session establishment.

## 9. Conclusion

The AMF baseline configuration is statically validated.
Runtime operation must be confirmed after GitOps deployment.
