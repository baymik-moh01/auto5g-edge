# Auto5G Edge - Technical Documentation

## 1. Project overview

Auto5G Edge is a laboratory private 5G network
designed for simulated autonomous vehicle
communication and Edge application integration.

The project combines:

- free5GC.
- UERANSIM.
- Kubernetes and Helm.
- GitHub Actions CI.
- Argo CD GitOps.
- Edge application integration.
- Python vehicle simulation.
- Network slicing.
- Quality of Service.

Network slicing, differentiated QoS enforcement and live
dashboard integration have been implemented and validated.

## 2. Phase 1 - Infrastructure

- [Infrastructure validation](integration/infrastructure-validation.md)
- [Infrastructure troubleshooting](integration/troubleshooting.md)

## 3. Phase 2 - 5G Core configuration

- [Reproduction guide](phase-2-reproduction-guide.md)
- [Validation report](5g-core-validation.md)
- [Security considerations](5g-core-security.md)
- [5G Core documentation](../5g-core/README.md)
- [Network function configurations](../5g-core/configs/README.md)
- [Helm documentation](../5g-core/helm/README.md)

## 4. Phase 3 - Continuous Integration

- [CI pipeline](ci-pipeline.md)
- [CI validation results](ci-validation-results.md)
- [Reproduction guide](phase-3-reproduction-guide.md)
- [Automated validation](../5g-core/validation/README.md)

## 5. Phase 4 - GitOps deployment

| Document | Description |
|---|---|
| [Technical report](reports/phase-4-report.md) | Implementation and engineering decisions |
| [Deployment architecture](architecture/phase-4-deployment.md) | Infrastructure, GitOps and 5G interfaces |
| [Validation results](phase-4-validation-results.md) | Observed results and acceptance criteria |
| [Reproduction guide](phase-4-reproduction-guide.md) | Deployment and verification procedure |
| [Infrastructure incident](integration/infrastructure-incident.md) | Observed instability and limitations |

### Phase 4 implementation status

| Objective | Status |
|---|---|
| K3s infrastructure | Deployed |
| Argo CD | Deployed |
| GitOps repository access | Configured |
| free5GC Baseline V1 | Deployed |
| Static configuration validation | 56/56 passed |
| NSSF regression validation | 5/5 passed |
| Kubernetes workload snapshot | 22/22 Ready |
| GitOps resource snapshot | 57/57 Synced |
| NRF registration inventory | 9 unique profiles |
| Subscriber provisioning | 2 subscribers |
| Private UE validation | 35/35 passed |
| Infrastructure stability | Unresolved |
| Phase acceptance | Conditional |

The Phase 4 results represent historical observations
collected on December 5, 2026.

End-to-end UE connectivity was subsequently validated
during Phases 5 and 6.

## 6. Phase 5 - RAN and UE integration

| Document | Description |
|---|---|
| [Technical report](reports/phase-5-report.md) | RAN integration and experimental results |
| [Integration architecture](architecture/phase-5-ran-integration.md) | gNB, UEs and 5G interfaces |
| [Validation results](phase-5-validation-results.md) | Registration, PDU sessions and connectivity |
| [Reproduction guide](phase-5-reproduction-guide.md) | RAN deployment and validation procedure |
| [Recovery and incidents](integration/phase-5-recovery-and-incidents.md) | Troubleshooting and laboratory limitations |

### Phase 5 implementation status

| Objective | Status |
|---|---|
| UERANSIM gNB | Validated |
| N2 NGAP connectivity | Validated |
| N3 GTP-U connectivity | Validated |
| UE registration | Validated |
| Baseline PDU sessions | Validated |
| Two simultaneous UEs | Validated |
| End-to-end connectivity | Validated |
| Infrastructure stability | Not fully established |
| Phase acceptance | Conditional functional pass |

## 7. Phase 6 - Edge and vehicle integration

| Document | Description |
|---|---|
| [Academic report](reports/phase-6-report.md) | Implementation, experiments and engineering decisions |
| [Integration architecture](architecture/phase-6-edge-integration.md) | Edge, vehicles, 5G communication and GitOps |
| [Validation results](phase-6-validation-results.md) | Test matrix and experimental metrics |
| [Reproduction guide](phase-6-reproduction-guide.md) | Application deployment and integration procedures |
| [Recovery and incidents](integration/phase-6-recovery-and-incidents.md) | Incidents, recovery and operational limitations |

[Final Phase 6 closure note](phase-6-closure.md)

### Phase 6 implementation status

| Objective | Status |
|---|---|
| Edge FastAPI application | Validated and merged |
| Edge automated tests | 12/12 passed |
| Vehicle integration tests | 72/72 passed |
| Python vehicle simulation | Functionally validated |
| Source-based policy routing | Validated |
| Single-vehicle 5G communication | Validated |
| Synchronized two-vehicle communication | Validated locally |
| Collision risk detection | Validated |
| SLOW_DOWN and RESUME commands | Validated |
| Command acknowledgements | 4 successful |
| Two-vehicle position requests | 2046 successful, 0 reported errors |
| Edge Helm deployment | Validated |
| GitHub Actions image publication | Validated |
| Private GHCR image retrieval | Validated |
| Immutable image digest | Validated |
| Edge Argo CD Application | Synced / Healthy at validation |
| free5gc Argo CD Application | Synced / Healthy at validation |
| Existing Edge Service preservation | Validated |
| Post-GitOps position requests | 902 successful, 0 reported errors |
| Controlled vehicle shutdown | Validated |
| Official vehicle synchronization integration | Validated and merged |
| Infrastructure stability | Not fully established |
| Phase acceptance | Functional acceptance completed |

The Phase 6 experimental results were collected
on December 17, 2026.

Application request counters represent the last
recorded periodic checkpoints.

They do not establish guaranteed network availability,
packet delivery ratios or deterministic latency.

The successful two-vehicle experiment used a locally
validated synchronization variant.

The official vehicle launcher correction was independently
validated and merged through PR #13 at revision 8a87e71.

## 8. Integration contracts

- [Contracts overview](../contracts/README.md)
- [Baseline V1 integration](../contracts/baseline-v1-integration.md)
- [Network contract](../contracts/network.md)
- [API contract](../contracts/api.md)
- [Simulation contract](../contracts/simulation.md)
- [QoS evaluation protocol](../contracts/qos-protocol.md)

## 9. Deployment configuration

### 9.1 free5GC

- [GitOps Application](../gitops/applications/free5gc-baseline.yaml)
- [Baseline Helm values](../gitops/environments/baseline/values.yaml)

### 9.2 Edge application

- [Edge application source](../edge/)
- [Edge Helm chart](../edge/helm/)
- [Edge CI workflow](../.github/workflows/edge-ci.yaml)
- [Edge GitOps Application](../gitops/applications/auto5g-edge-baseline.yaml)
- [Edge baseline values](../gitops/environments/baseline/edge-values.yaml)

Both applications are managed through Argo CD.

The Edge deployment uses a validated private GHCR
container image referenced by its immutable digest.

Synchronization remains manually controlled.

Independent Helm upgrades or uninstallation must
not be performed against the existing Argo CD-managed
Edge Deployment and Service.

## 10. Baseline evolution

| Baseline | Objective | Status |
|---|---|---|
| V1 | Baseline connectivity and Edge integration | Validated |
| V2 | Independent Telemetry and Safety slices | Validated |
| V3 | Differentiated QoS enforcement | Validated |

The final V3 configuration provides two PDU sessions
per vehicle and differentiated QoS scheduling.

## 11. Final project status

| Phase | Objective | Status |
|---|---|---|
| Phase 1 | Infrastructure preparation | Completed |
| Phase 2 | 5G Core configuration | Completed |
| Phase 3 | Continuous Integration | Completed |
| Phase 4 | GitOps deployment | Completed |
| Phase 5 | RAN and UE integration | Completed |
| Phase 6 | Edge and vehicle integration | Completed |
| Phase 7 | Network slicing and QoS | Completed |
| Phase 8 | Experimental performance evaluation | Completed |
| Phase 9 | Final integration and demonstration | Functionally validated |

## 12. Documentation security

Authentication secrets, private SSH keys,
private UE configurations, registry tokens
and administrative passwords must not be
committed to Git.

Screenshots, diagnostic outputs and packet captures
must be reviewed before sharing.

Historical experimental evidence is maintained
separately from the documentation.

## 13. Known limitations

The laboratory experiences intermittent kernel
scheduling and timing anomalies.

Temporary radio link failures, PDU session delays,
probe timeouts and Kubernetes node availability
interruptions were observed during integration.

The definitive causal relationships remain unconfirmed.

Successful functional integration was subsequently
demonstrated during controlled experiments.

Remaining limitations include:

- Single-node Kubernetes infrastructure.
- In-memory Edge application state.
- Simulated radio access and vehicles.
- Validation limited to the tested UE counts.
- Manual GitOps synchronization.
- No established long-duration availability guarantee.
- No production-scale QoS or universal URLLC guarantee.

Reliable QoS evaluation requires dedicated controlled
experiments and explicit consideration of the
laboratory infrastructure limitations.

## 14. Phase 7 — Network Slicing and QoS

- [Technical report](reports/phase-7-report.md)
- [Architecture](architecture/phase-7-slicing-qos.md)
- [Validation results](phase-7-validation-results.md)
- [Reproduction guide](phase-7-reproduction-guide.md)
- [Recovery and incidents](integration/phase-7-recovery-and-incidents.md)

## 15. Phase 8 — Performance Evaluation and QoS Validation

- [Phase 8 report](reports/phase-8-report.md)
- [Experimental validation results](phase-8-validation-results.md)
- [Reproduction guide](phase-8-reproduction-guide.md)
- [Recovery and incidents](integration/phase-8-recovery-and-incidents.md)
- [Experimental automation](../qos/automation/phase8/README.md)
- [Experimental evidence](reports/phase-8-assets/)


## 16. Phase 9 — Final Integration and Demonstration

| Document | Description |
|---|---|
| [Technical report](reports/phase-9-report.md) | Final integration and system demonstration |
| [Architecture](architecture/phase-9-final-integration.md) | Complete end-to-end architecture |
| [Validation results](phase-9-validation-results.md) | Functional acceptance tests |
| [Reproduction guide](phase-9-reproduction-guide.md) | Final demonstration procedure |
| [Closure](phase-9-closure.md) | Final technical project status |
| [Experimental evidence](reports/phase-9-assets/evidence/) | Raw validation results |

The final experimental campaign consists of 21 main
experiments and 9 dedicated TCP throughput experiments.

The complete two-vehicle architecture was functionally
validated on December 20, 2026.

## Phase 10 — Scalability Extension

- [Technical report](reports/phase-10-report.md)
- [Validation results](phase-10-validation-results.md)
- [Reproduction guide](phase-10-reproduction-guide.md)
- [Recovery and incidents](integration/phase-10-recovery-and-incidents.md)
