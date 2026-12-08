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
- Network slicing.
- Quality of Service.
- Edge application integration.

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

The validation results represent historical observations
collected on December 5, 2026.

They do not establish continuous infrastructure
availability or successful end-to-end UE connectivity.

## 6. Integration contracts

- [Contracts overview](../contracts/README.md)
- [Baseline V1 integration](../contracts/baseline-v1-integration.md)
- [Network contract](../contracts/network.md)
- [API contract](../contracts/api.md)
- [Simulation contract](../contracts/simulation.md)
- [QoS evaluation protocol](../contracts/qos-protocol.md)

## 7. Deployment configuration

- [GitOps Application](../gitops/applications/free5gc-baseline.yaml)
- [Baseline Helm values](../gitops/environments/baseline/values.yaml)

## 8. Baseline evolution

| Baseline | Objective | Status |
|---|---|---|
| V1 | Telemetry connectivity | Core deployed; runtime integration pending |
| V2 | Telemetry and Safety slicing | Planned |
| V3 | Differentiated QoS enforcement | Planned |

## 9. Documentation security

Authentication secrets, private SSH keys,
private UE configurations and administrative
passwords must not be committed to Git.

Screenshots and diagnostic outputs must be
reviewed before sharing.

## 10. Known limitations

The current infrastructure experiences intermittent
kernel scheduling and timing anomalies.

The definitive root cause remains unconfirmed.

Functional integration requires additional runtime
verification, including current PFCP communication,
UE authentication, registration and PDU sessions.

Reliable QoS benchmarking is deferred until
the infrastructure is sufficiently stable.
