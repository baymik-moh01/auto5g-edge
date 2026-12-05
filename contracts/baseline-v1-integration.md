# Auto5G Edge — Baseline V1 Integration Contract

## 1. Objective

Integrate the deployed free5GC Core with UERANSIM
and establish IPv4 PDU sessions for CAR01 and CAR02
using the Telemetry slice.

## 2. Responsibilities

### Group 1 — 5G Core

- Maintain free5GC, Kubernetes and Argo CD.
- Provision the two subscribers.
- Provide private UE authentication configurations.
- Validate AMF, SMF, UPF and subscriber data.
- Verify N2 and N3 endpoints before integration.

### Group 2 — UERANSIM and Vehicles

- Configure and launch the simulated gNB.
- Configure and launch both simulated UEs.
- Establish UE registration and PDU sessions.
- Ensure vehicle traffic uses the correct UE interface.
- Validate connectivity before launching vehicle scripts.

## 3. Infrastructure

| Parameter | Value |
|---|---|
| Core VM | 192.168.56.10 |
| UERANSIM VM | 192.168.56.20 |
| Kubernetes Pod CIDR | 10.42.0.0/16 |
| Kubernetes Service CIDR | 10.43.0.0/16 |
| AMF N2 endpoint | 192.168.56.10:31412/SCTP |
| Current UPF N3 endpoint | 10.42.0.27:2152/UDP |
| UE IPv4 pool | 10.61.0.0/16 |

The UPF Pod IP is dynamic and must be verified
before each integration session.

## 4. PLMN and slice configuration

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| PLMN | 00101 |
| TAC | 000001 |
| Slice name | Telemetry |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| PDU session type | IPv4 |
| Default 5QI | 9 |
| Charging | Offline |
| IPv4 allocation | Dynamic |

## 5. Subscriber identities

| Vehicle | SUPI |
|---|---|
| CAR01 | imsi-001010000000001 |
| CAR02 | imsi-001010000000002 |

Both subscribers are provisioned in free5GC.

Authentication method: 5G-AKA.
Operator code type: OPC.
Authentication Management Field: 8000.

Each subscriber has independent authentication credentials.

## 6. Private configuration handover

The following files are generated outside Git:

- ue-car01-baseline.yaml
- ue-car02-baseline.yaml

Both files have owner-only permissions (600).

Authentication keys and OPc values must never be
committed to the repository.

Only authorized integration team members may receive
the private UE configuration files.

## 7. Validation results

- Two subscriber profiles provisioned in free5GC.
- Nine subscription/policy records per subscriber.
- MongoDB persistent storage verified.
- Authentication credential formats validated.
- S-NSSAI and DNN subscription parameters validated.
- CAR01 static configuration: 16/16 checks passed.
- CAR02 static configuration: 16/16 checks passed.
- Cross-subscriber validation: 3/3 checks passed.
- Total private UE configuration validation: 35/35.

The private UE credentials match the locally generated
subscriber credentials. MongoDB credential formats have
been validated, but exact credential equality between
MongoDB and the private UE files has not yet been
independently verified.

Successful runtime 5G-AKA authentication remains pending.

## 8. Integration prerequisites

Before launching UERANSIM:

- Verify that the 5G Core is healthy.
- Verify that NRF registrations are consistent.
- Verify the SMF-UPF PFCP association.
- Verify the current UPF Pod IP.
- Verify VM2 routing towards the Kubernetes Pod network.
- Configure the gNB to use AMF NodePort 31412.
- Review UE TUN netmask and network namespace isolation.
- Review duplicate equipment identities in UE templates.
- Confirm private credentials have been transferred securely.

## 9. Runtime acceptance criteria

- Successful gNB NG Setup.
- Successful 5G-AKA authentication for both UEs.
- Successful UE registration.
- Successful IPv4 PDU session establishment.
- UE addresses allocated from 10.61.0.0/16.
- Distinct UE IPv4 addresses.
- Successful end-to-end connectivity.
- Vehicle traffic associated with the intended UE interface.

These runtime tests have not yet been executed.

## 10. Known limitations

The VirtualBox infrastructure experiences intermittent
kernel soft lockups and virtual timing anomalies.

The existing Windows and virtualization configurations
are intentionally preserved.

Functional integration may proceed when the infrastructure
is responsive. Reliable QoS benchmarking requires
sufficiently stable infrastructure.

The current baseline contains only the Telemetry slice.
The Safety slice and differentiated QoS enforcement
will be introduced in later phases.
