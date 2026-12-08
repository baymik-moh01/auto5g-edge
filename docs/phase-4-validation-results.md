# Auto5G Edge — Phase 4 Validation Results

## 1. Objective

Validate the deployment of free5GC Baseline V1
on the K3s infrastructure using Argo CD.

This report consolidates the observed deployment,
configuration, functional and resource validation
results collected on December 5, 2026.

The scope excludes actual UERANSIM registration,
PDU session establishment and QoS benchmarking.

## 2. Validation environment

| Component | Configuration |
|---|---|
| VM | 5g-core |
| VM IP | 192.168.56.10 |
| CPU allocation | 4 vCPUs |
| RAM allocation | 12 GiB |
| Operating system | Ubuntu 24.04.3 LTS |
| Kernel | 6.8.0-151-generic |
| Kubernetes | K3s v1.34.13+k3s1 |
| Helm | 3.19.0 |
| Argo CD | v3.6.3 |
| free5GC baseline | v4.2.2 |
| gtp5g | 0.9.16 |
| MongoDB | 7.0.9 |

VM2 remained switched off during Phase 4 closure.
No simulated UEs or vehicle traffic were active.

## 3. Git and CI validation

| Pull request | Objective | Result |
|---|---|---|
| PR 7 | Argo CD Application definition | Merged |
| PR 8 | NSSF baseline correction | Merged |
| PR 9 | Baseline integration contract | Merged |

### Validated revisions

| Revision | Purpose |
|---|---|
| 52a0048 | Initial GitOps Application |
| c5f989f | NSSF runtime configuration correction |
| c66423b | Integration contract documentation |

Final repository revision:

c66423b0747b16af33531b735a7c80010ec4ff30

The local main and remote main revisions were identical
during the final Git verification.

### Automated validation

| Test category | Result |
|---|---|
| Baseline static configuration checks | 56/56 |
| NSSF manual negative regression tests | 5/5 |
| PR 8 CI validation | Passed |
| PR 9 CI validation | Passed |

The five negative NSSF tests verify that the validator
rejects incorrect or inconsistent configurations.

These regression tests were executed manually.
They are not claimed to be part of the CI workflow.

Static CI validation does not establish runtime
5G authentication or user-plane connectivity.

## 4. Kubernetes deployment validation

Final health snapshot: December 5, 2026 at 17:44 UTC.

| Component | Result |
|---|---|
| K3s service | Active |
| Kubernetes API readyz | ok |
| Node | Ready |
| kube-system pods | 3/3 Ready |
| Argo CD pods | 7/7 Ready |
| free5GC pods | 12/12 Ready |
| Total pods | 22/22 Ready |
| free5GC deployments | 11/11 Available |
| MongoDB StatefulSet | 1/1 Ready |
| MongoDB PVC | Bound |

All workloads were Running and Ready at the
recorded observation time.

### Restart counters

| Component | Cumulative restarts |
|---|---:|
| CoreDNS | 2 |
| local-path-provisioner | 2 |
| metrics-server | 18 |
| AUSF | 1 |
| WebUI | 1 |
| Remaining 17 pods | 0 |

The restart counters are cumulative and include
events that may predate Phase 4.

### Acceptance

Eight of nine infrastructure acceptance criteria
were satisfied.

The remaining criterion concerning unresolved
critical infrastructure failures was not satisfied.

Kubernetes health acceptance is therefore conditional.

## 5. GitOps deployment validation

Final reconciliation timestamp:

2026-12-05T17:51:47Z

| Parameter | Result |
|---|---|
| Application | free5gc |
| Application namespace | argocd |
| Target namespace | free5gc |
| Target revision | main |
| Sync status | Synced |
| Health status | Healthy |
| Last operation phase | Succeeded |
| Managed resources | 57 |
| Synced resources | 57 |
| OutOfSync resources | 0 |

### Managed resource inventory

| Resource type | Count |
|---|---:|
| ConfigMap | 13 |
| Deployment | 11 |
| NetworkPolicy | 1 |
| PodDisruptionBudget | 1 |
| Secret | 14 |
| Service | 15 |
| ServiceAccount | 1 |
| StatefulSet | 1 |
| Total | 57 |

### Revision consistency

Compared revision:

c66423b0747b16af33531b735a7c80010ec4ff30

Last synchronization revision:

c5f989fc704fdf4b0d009705f6933b3ff27d3249

PR 9 introduced documentation only.

Argo CD compared the latest revision and reported
all resources as Synced without another deployment
operation.

## 6. MongoDB validation

| Verification | Result |
|---|---|
| MongoDB pod readiness | 1/1 |
| MongoDB ping | ok: 1 |
| MongoDB restarts | 0 |
| PVC | datadir-mongodb-0 |
| PVC capacity | 6 GiB |
| StorageClass | local-path |
| Access mode | ReadWriteOnce |
| PVC status | Bound |

Persistent volume identity:

pvc-57b77eb6-3a0b-4bb5-b28d-4d5b8d68d719

The volume identity remained unchanged during
the observed deployment and recovery events.

Database backup and restore testing was not performed.

## 7. NRF registration validation

The final MongoDB NRF inventory contained the
following registered network function profiles.

| NF type | Registered profiles |
|---|---:|
| AF | 1 |
| AMF | 1 |
| AUSF | 1 |
| CHF | 1 |
| NSSF | 1 |
| PCF | 1 |
| SMF | 1 |
| UDM | 1 |
| UDR | 1 |
| Total | 9 |

All nine profiles had REGISTERED status.

### Duplicate registration correction

Earlier validation identified duplicate AF and
AUSF registration profiles following restarts.

The obsolete profiles were investigated and removed
using the NRF management API.

Validation results:

| Metric | Before cleanup | After cleanup |
|---|---:|---:|
| Registered profiles | 11 | 9 |
| AF profiles | 2 | 1 |
| AUSF profiles | 2 | 1 |

The cleanup removed exactly two obsolete profiles.
The other nine profiles were preserved.

The final inventory showed no recurrence of
duplicate registrations.

Stored registration status does not independently
prove live communication with every network function.

## 8. AMF and N2 validation

| Parameter | Observed result |
|---|---|
| Service type | NodePort |
| Service name | free5gc-free5gc-amf-amf-n2 |
| ClusterIP | 10.43.144.242 |
| External port | 31412 |
| Internal port | 38412 |
| Protocol | SCTP |
| Endpoint address | 10.42.0.24 |
| Endpoint readiness | True |
| SCTP listener | 0.0.0.0:38412 |

All local AMF endpoint and listener checks passed.

External gNB connectivity and NG Setup
have not yet been tested.

## 9. SMF and UPF validation

### Local socket verification

| Component | Interface | Endpoint | Result |
|---|---|---|---|
| SMF | N4 PFCP | 10.42.0.23:8805/UDP | PASS |
| UPF | N4 PFCP | 10.42.0.27:8805/UDP | PASS |
| UPF | N3 GTP-U | 10.42.0.27:2152/UDP | PASS |

### Initial PFCP association

The deployment logs recorded:

| Timestamp UTC | Event |
|---|---|
| 11:13:19.309 | SMF sends Association Setup Request |
| 11:13:19.313 | UPF receives Association Setup Request |
| 11:13:19.314 | SMF receives Accepted Response |
| 11:13:19.316 | SMF reports association established |

Initial PFCP association establishment was successful.

The timestamps are historical startup evidence
and are not a reliable latency benchmark.

Local UDP socket presence does not establish
current PFCP peer communication.

Current association health following infrastructure
interruptions remains to be independently verified.

### User-plane infrastructure

| Verification | Result |
|---|---|
| gtp5g kernel module | Loaded |
| gtp5g version | 0.9.16 |
| UPF GTP interface | Present |
| UE pool route | 10.61.0.0/16 |
| IP forwarding | Enabled |
| Baseline NAT rule | Present |

Actual UE traffic and user-plane forwarding
remain pending integration.

## 10. NSSF baseline correction

The initial NSSF configuration contained legacy
example slice and AMF selection entries.

The correction introduced baseline-specific
selection configuration through Helm values.

Final intended runtime configuration:

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| TAC | 000001 |
| SST | 1 |
| SD | 000001 |
| NSI identifier | 11 |
| AMF set | 3f8 |
| Static legacy AMF identities | Removed |

The corrected rendered manifests retained
57 Kubernetes resources.

Only the NSSF ConfigMap and Deployment changed.

The NSSF pod was replaced successfully while
the other eleven free5GC pods remained unchanged
during the observed rollout.

The new NSSF instance registered with NRF.

The old NSSF registration was removed.

Actual UE slice selection remains untested.

## 11. Subscriber provisioning validation

Two subscribers were created using the WebUI.

| Vehicle | SUPI | Result |
|---|---|---|
| CAR01 | imsi-001010000000001 | Provisioned |
| CAR02 | imsi-001010000000002 | Provisioned |

### Authentication configuration

| Parameter | Value |
|---|---|
| Authentication method | 5G_AKA |
| Operator code type | OPC |
| AMF field | 8000 |
| Initial SQN | 000000000023 |
| Key format | 32 hexadecimal characters |
| OPc format | 32 hexadecimal characters |

Independent credentials were generated for
each subscriber.

Authentication secrets are excluded from this report.

### Access and session management

| Parameter | Value |
|---|---|
| PLMN | 00101 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| PDU session type | IPv4 |
| Default SSC mode | SSC_MODE_1 |
| Default 5QI | 9 |
| ARP priority | 8 |
| UE uplink AMBR | 1 Gbps |
| UE downlink AMBR | 2 Gbps |
| Session uplink AMBR | 1000 Mbps |
| Session downlink AMBR | 1000 Mbps |
| SMF selection slice | 01000001 |

These are subscription parameters rather than
measured throughput or QoS results.

### Database persistence

Nine subscription and policy records
were found for each subscriber.

| Subscriber | Records |
|---|---:|
| CAR01 | 9 |
| CAR02 | 9 |
| Total | 18 |

Both subscribers remained present in the final
access management subscription inventory.

## 12. Private UERANSIM configuration validation

Private YAML configurations were generated from
the Group 2 baseline templates.

The files were stored outside Git with
owner-only permissions.

| Validation category | Result |
|---|---|
| CAR01 configuration | 16/16 |
| CAR02 configuration | 16/16 |
| Cross-subscriber checks | 3/3 |
| Total | 35/35 |

Validation included:

- Correct SUPI.
- Correct MCC and MNC.
- Authentication key matches local credential source.
- OPc matches local credential source.
- Valid key and OPc formats.
- Correct operator code type.
- Correct AMF field.
- Single IPv4 PDU session configuration.
- Correct DNN.
- Correct session and configured NSSAI.
- Correct default NSSAI.
- Secure file permissions.
- Distinct SUPIs, keys and OPc values.

The private configurations were sent to Group 2.

Receipt confirmation remains pending.

Exact equality between MongoDB credentials
and the private UE credentials has not been
independently verified.

Successful runtime authentication remains pending.

## 13. Resource consumption validation

Measurements were collected at approximately
18:06 UTC on December 5, 2026.

### VM and node resources

| Metric | Observed value |
|---|---|
| Allocated CPU | 4 vCPUs |
| Node CPU usage | 808m |
| Node CPU utilization | 20 percent |
| Node memory usage | 2159 MiB |
| Node memory utilization | 18 percent |
| Available VM memory | 9.7 GiB |
| Root filesystem size | 98 GiB |
| Root filesystem used | 13 GiB |
| Root filesystem available | 81 GiB |
| Filesystem utilization | 14 percent |
| Swap | Disabled |

### Namespace resource consumption

The first pod-level resource snapshot showed:

| Namespace | Pods | CPU | Memory |
|---|---:|---:|---:|
| kube-system | 3 | 10m | 81 MiB |
| argocd | 7 | 12m | 202 MiB |
| free5gc | 12 | 284m | 178 MiB |
| Total | 22 | 306m | 461 MiB |

### Individual free5GC components

| Component | CPU | Memory |
|---|---:|---:|
| AMF | 21m | 8 MiB |
| AUSF | 15m | 14 MiB |
| CHF | 23m | 12 MiB |
| NRF | 2m | 8 MiB |
| NSSF | 14m | 7 MiB |
| PCF | 18m | 8 MiB |
| SMF | 24m | 7 MiB |
| UDM | 13m | 7 MiB |
| UDR | 20m | 8 MiB |
| UPF | 33m | 6 MiB |
| WebUI | 2m | 12 MiB |
| MongoDB | 99m | 81 MiB |
| Total | 284m | 178 MiB |

The individual component totals match the namespace totals.

### Configured requests and limits

| Resource | Requests | Limits |
|---|---:|---:|
| CPU | 2050m | 3850m |
| Memory | 2304 MiB | 4352 MiB |

These totals cover regular application containers.
Init containers and other namespaces are excluded.

### Node resource evolution

| Deployment stage | CPU | Memory |
|---|---:|---:|
| Before Argo CD installation | 192m | 1039 MiB |
| After Argo CD installation | 170m | 1433 MiB |
| Initial free5GC deployment | 1244m | 2007 MiB |
| Final baseline snapshot | 808m | 2159 MiB |

The values are independent point-in-time observations.
They are not controlled load-test measurements.

No connected UEs or vehicle traffic were active.

## 14. Infrastructure stability

The infrastructure incident remains unresolved.

| Metric | Final observed value |
|---|---|
| CPU pressure avg10 | 31.94 percent |
| Memory pressure avg10 | 0.00 percent |
| I/O pressure avg10 | 0.01 percent |
| Load average 1 minute | 7.94 |
| Load average 5 minutes | 17.95 |
| Load average 15 minutes | 29.94 |

All four virtual CPUs experienced kernel soft lockups.

The Windows hypervisor and VirtualBox NEM interaction
is a suspected contributing factor.

The definitive root cause is unconfirmed.

No permanent infrastructure correction was applied.

See the [infrastructure incident report](integration/infrastructure-incident.md).

## 15. Final acceptance matrix

| Validation objective | Result |
|---|---|
| K3s deployment | PASS |
| Kubernetes workload readiness | PASS at observation |
| Argo CD installation | PASS |
| Repository access | PASS |
| GitOps reconciliation | PASS |
| Baseline CI validation | PASS |
| NSSF regression validation | PASS |
| free5GC deployment | PASS |
| MongoDB connectivity | PASS |
| Persistent storage | PASS |
| NRF registration inventory | PASS |
| AMF endpoint and listener | PASS |
| Initial PFCP association | PASS - historical |
| SMF and UPF local sockets | PASS |
| Subscriber provisioning | PASS |
| Subscriber database persistence | PASS |
| Private UE static validation | PASS |
| Integration contract | PASS |
| Private configuration handover | Sent |
| Group 2 receipt confirmation | Pending |
| Exact database credential equality | Pending |
| Continuous infrastructure stability | Not established |
| Current PFCP peer communication | Pending |
| gNB NG Setup | Not tested |
| Runtime 5G-AKA authentication | Not tested |
| UE registration | Not tested |
| PDU session establishment | Not tested |
| End-to-end traffic | Not tested |
| Safety slice integration | Future phase |
| QoS enforcement and benchmarking | Deferred |

## 16. Conclusion

Phase 4 successfully established the free5GC
Baseline V1 deployment using GitOps.

The core configuration, Kubernetes resources,
subscriber profiles and integration contract
were validated within the intended deployment scope.

Infrastructure instability prevents unconditional
acceptance and reliable performance benchmarking.

Phase 4 is conditionally accepted for further
functional integration.

No production readiness, continuous availability
or validated QoS performance is claimed.
