# Phase 6 — Integration Incidents and Recovery

## 1. Purpose

This document records the technical incidents encountered
during Edge and vehicle integration, their observed impact,
the diagnostic methodology, the implemented corrections,
and the remaining limitations.

The objective is to preserve operational knowledge and
support reproducible recovery during subsequent phases.

## 2. Incident Summary

| ID | Incident | Status |
|---|---|---|
| INC-6-01 | Vehicle startup synchronization | Local correction validated |
| INC-6-02 | Delayed PDU session establishment | Recovered |
| INC-6-03 | Radio link failure during vehicle execution | Recovered; cause not fully established |
| INC-6-04 | Residual policy routing after interruption | Cleaned |
| INC-6-05 | Temporary VM infrastructure instability | Laboratory limitation |
| INC-6-06 | Initial GHCR image delivery requirement | Resolved |
| INC-6-07 | Temporary readiness probe failures | Recovered |
| INC-6-08 | Temporary Kubernetes NodeNotReady state | Recovered |
| INC-6-09 | Migration from Helm to Argo CD | Resolved |
| INC-6-10 | GitHub Actions runtime deprecation warning | Non-blocking |

## 3. INC-6-01 — Vehicle Startup Synchronization

### 3.1 Context

The collision avoidance scenario requires two simulated
vehicles to approach the same intersection at approximately
the same time.

CAR-01 and CAR-02 independently establish their UE
registration and PDU sessions.

These procedures do not necessarily complete simultaneously.

### 3.2 Observed Problem

Starting each vehicle agent immediately after its individual
network initialization introduces an uncontrolled difference
between vehicle departure times.

Consequently, one vehicle may cross the intersection before
the second vehicle reaches the collision detection area.

This can prevent the intended collision avoidance scenario
even when both vehicle implementations are functional.

### 3.3 Correction

An optional shared startup barrier was introduced in a local
integration variant of the vehicle launcher.

The mechanism separates network preparation from application
agent execution.

The startup sequence becomes:

1. Start the UE.
2. Establish the PDU session.
3. Configure source-based policy routing.
4. Verify source-bound Edge connectivity.
5. Wait for the shared startup signal.
6. Start the Python vehicle agent.

Two environment variables control the mechanism:

| Variable | Purpose |
|---|---|
| START_GATE | Shared synchronization signal file |
| GATE_TIMEOUT | Maximum synchronization waiting duration |

The waiting loop verifies that the UE process remains
available and terminates if the configured timeout expires.

### 3.4 Synchronization Implementation

The following logic represents the locally validated
integration correction:

```bash
if [[ -n "${START_GATE:-}" ]]; then
    GATE_DEADLINE=$((SECONDS + ${GATE_TIMEOUT:-180}))

    echo "$VEHICLE READY - waiting for shared start signal"

    while [[ ! -f "$START_GATE" ]]; do
        if ! kill -0 "$UE_PID" 2>/dev/null; then
            echo "$VEHICLE: UE stopped while waiting"
            exit 1
        fi

        if (( SECONDS >= GATE_DEADLINE )); then
            echo "$VEHICLE: synchronization timeout"
            exit 1
        fi

        sleep 0.1
    done

    echo "$VEHICLE START - $(date -u +%FT%T.%3NZ)"
fi
```

The existing launcher cleanup mechanism remains responsible
for terminating processes and removing routing configuration.

The optional gate does not modify the default single-vehicle
startup behavior.

### 3.5 Validation

The successful two-vehicle experiment validated:

- Independent UE preparation.
- Two established baseline PDU sessions.
- Distinct UE source addresses.
- Source-bound Edge connectivity for both vehicles.
- Shared startup signal release.
- Collision risk detection.
- Control command delivery.
- Command acknowledgement.
- Controlled shutdown.

The mechanism was validated in the local integration
environment.

Its official integration into start_vehicle.sh remains
pending in PR #13 at the time of writing.

## 4. INC-6-02 — Delayed PDU Session Establishment

### 4.1 Observed Symptoms

During an initial single-vehicle experiment, UE registration
was followed by a delayed PDU session establishment.

The AMF reported communication timeouts involving the SMF.

Observed sequence:

| Time | Observation |
|---|---|
| 12:57:09 | Initial SMF communication timeout |
| 12:57:19 | Additional timeout |
| 12:57:28 | PDU session establishment completed |

The application subsequently communicated with the Edge
server.

### 4.2 Diagnostic Methodology

The investigation examined:

- UERANSIM UE logs.
- gNB NGAP logs.
- AMF logs.
- SMF logs.
- UPF logs.
- PDU session address allocation.
- TUN interface creation.
- Source-bound connectivity.

Useful commands include:

```bash
sudo kubectl get pods -n free5gc

sudo kubectl logs -n free5gc \
  deployment/free5gc-free5gc-amf-amf --tail=100

sudo kubectl logs -n free5gc \
  deployment/free5gc-free5gc-smf-smf --tail=100
```

Resource names must be verified against the active cluster
before executing diagnostic commands.

### 4.3 Operational Adaptation

A bounded PDU session waiting period was used:

```bash
SESSION_TIMEOUT=90
```

This accommodates variable startup times without allowing
the launcher to wait indefinitely.

### 4.4 Conclusion

The PDU session eventually established successfully.

The available evidence does not prove a persistent
configuration error in the SMF or AMF.

The incident demonstrates the need to tolerate variable
control-plane response times in the laboratory.

## 5. INC-6-03 — Radio Link Failure

### 5.1 Initial Single-Vehicle Experiment

The first extended CAR-01 experiment initially transmitted
application traffic successfully.

Subsequently, UERANSIM reported radio link failure.

The UE attempted to recover connectivity, but application
traffic became unavailable.

The final available agent counters were:

| Stream | Successful | Failed |
|---|---|---|
| Telemetry | 436 | 65 |
| Safety | 434 | 63 |
| Total | 870 | 128 |

The observed application request success rate was:

    870 / 998 = 87.17 percent

These counters describe the complete recorded checkpoint,
including the failure period.

They must not be interpreted as a successful uninterrupted
performance test.

### 5.2 Observed Timeline

| Time | Observation |
|---|---|
| 13:01:07 | Last recorded Edge vehicle update |
| 13:01:27 | UE radio link failure reported |
| 13:01:38 | gNB reported loss of the original UE signal |
| 13:01:40 | UE registration recovery observed |

The replacement UE context did not restore the original
application connectivity during this experiment.

### 5.3 Packet Capture

A GTP-U packet capture was collected on VM1.

Evidence file:

    evidence/car01-gtpu.pcap

Observed packet counters:

| Parameter | Count |
|---|---|
| Total captured N3 packets | 9448 |
| Uplink packets | 4726 |
| Downlink packets | 4722 |
| Capture drops | 0 |

The corresponding UPF interface counters were examined.

These observations confirm GTP-U traffic activity during
the captured interval.

The difference between uplink and downlink packet counts
does not establish a packet loss rate because these
directions do not necessarily contain matching traffic.

Checksum warnings in captured packets may result from
network checksum offloading.

They are not sufficient evidence of corrupted traffic.

### 5.4 Initial Two-Vehicle Startup Attempts

During subsequent two-vehicle integration attempts, CAR-01
again experienced registration or radio-link recovery
problems.

Observed symptoms included:

- Radio link failure.
- Loss of the original UE context.
- AMF selection failure during recovery.
- PDU session startup timeout.

CAR-02 successfully established its baseline PDU session
during one of these attempts.

The synchronization timeout prevented the waiting
application agent from running indefinitely.

### 5.5 Successful Recovery Procedure

A fresh gNB process was started.

CAR-02 was launched first, followed approximately
15 seconds later by CAR-01.

Both vehicles completed their network preparation.

The shared synchronization signal was released only after
both source-bound connectivity checks succeeded.

The experiment subsequently completed successfully.

The change in startup order is recorded as part of the
successful procedure.

It is not established as the definitive correction for
the earlier radio link failure.

### 5.6 Successful Integration Results

The successful run validated:

- Two concurrent baseline PDU sessions.
- Both application traffic streams.
- Collision risk detection.
- SLOW_DOWN and RESUME commands.
- Four command acknowledgements.
- Controlled shutdown.

The last recorded agent checkpoints reported:

| Vehicle | Telemetry OK | Safety OK | Errors |
|---|---|---|---|
| CAR-01 | 512 | 512 | 0 |
| CAR-02 | 511 | 511 | 0 |
| Total | 1023 | 1023 | 0 |

The successful run therefore recorded 2046 position
requests with zero reported errors at the last checkpoints.

## 6. INC-6-04 — Residual Policy Routing

### 6.1 Observed Problem

Following an interrupted single-vehicle experiment,
vehicle processes and the TUN interface were no longer
present.

However, vehicle-specific policy routing rules remained.

The associated rollback journal was also present.

Residual components included:

- Routing table 2001.
- Policy rule priorities 200 and 201.
- CAR-01 routing journal.

This situation occurred after interruption of a foreground
command pipeline.

The exact signal propagation behavior was not fully
established.

### 6.2 Recovery

The routing manager provides a dedicated cleanup operation.

On VM2:

```bash
cd ~/auto5g-phase6

sudo python3 ueransim/scripts/configure_routing.py \
  cleanup --vehicle CAR-01
```

The operation removes the recorded vehicle-specific
routing configuration.

### 6.3 Verification

```bash
ip -br addr

ip rule show

ip route show table 2001 2>/dev/null || true

sudo find /run/auto5g \
  -name '*routing.json' -print
```

The recovered environment contained:

- No residual CAR-01 TUN interface.
- No residual CAR-01 policy routing rules.
- No remaining routes in table 2001.
- No remaining CAR-01 routing journal.

Repeating the cleanup operation also succeeded.

This validated idempotent recovery for the observed
residual routing configuration.

### 6.4 Preventive Operating Procedure

Controlled SIGTERM termination was selected as the
preferred vehicle shutdown procedure.

Example for the original single-vehicle launcher:

```bash
sudo pkill -TERM -f \
  '^bash ueransim/scripts/start_vehicle.sh CAR-01 baseline'
```

The locally modified synchronized launcher uses its
corresponding script name.

Only the intended vehicle process must be targeted.

Subsequent verification must confirm that the Python
agent, UE process, TUN interface, routing rules and
routing journal have been removed.

### 6.5 Validation

Controlled SIGTERM shutdown succeeded for both vehicles
during the successful two-vehicle experiment.

It also succeeded during the later post-GitOps
single-vehicle experiment.

These successful results do not establish that every
possible abrupt termination scenario is recoverable
automatically.

## 7. INC-6-05 — Temporary Infrastructure Instability

### 7.1 Context

The laboratory operates on virtual machines hosted
on a Windows workstation.

VM1 hosts the K3s cluster, free5GC network functions
and the Edge application.

VM2 hosts UERANSIM and the simulated vehicle agents.

### 7.2 Observed Symptoms

The VM1 kernel reported CPU soft-lockup warnings.

Some observed warnings exceeded normal scheduling
intervals substantially.

Intermittent application and network timeouts were
also recorded during integration testing.

### 7.3 Infrastructure Investigation

The investigation examined:

- Available host memory.
- VM resource allocations.
- Guest CPU scheduling.
- VirtualBox execution mode.
- Guest kernel logs.
- Clock synchronization.
- Kubernetes Pod status.
- Background workstation workloads.

VirtualBox reported use of its NEM execution mode
and a slow execution warning.

An additional idle observation was performed after
reducing background workloads.

A new soft-lockup warning was still observed.

### 7.4 Diagnostic Limitations

The available observations establish intermittent
virtualized infrastructure instability.

They do not conclusively establish that the hypervisor
caused every radio link failure, PDU session timeout
or application connectivity interruption.

No deterministic causal relationship was proven.

### 7.5 Operational Decision

Major workstation or hypervisor reconfiguration was
excluded from the academic project scope.

The existing environment was retained.

The project continued using:

- Bounded startup timeouts.
- Controlled process lifecycle management.
- Short functional validation experiments.
- Explicit infrastructure health checks.
- Evidence collection.

### 7.6 Remaining Limitation

The virtualized laboratory cannot be considered a
production-grade availability or deterministic latency
evaluation environment.

This limitation must be considered when interpreting
future QoS and performance measurements.

## 8. INC-6-06 — Private Container Registry Access

### 8.1 Context

The initial Edge deployment used a locally built
container image imported into K3s.

This approach did not require registry authentication.

The final DevOps architecture publishes validated
container images to a private GHCR repository.

K3s therefore requires authentication to retrieve
the published image.

### 8.2 Credential Separation

GitHub Actions uses its workflow GITHUB_TOKEN to
publish validated images.

K3s uses a separate classic personal access token
with read:packages permission.

The read-only credential is not used to modify the
Git repository or publish container images.

### 8.3 Implementation

The registry credential is stored in the following
Kubernetes Secret:

| Parameter | Value |
|---|---|
| Name | ghcr-pull-secret |
| Namespace | auto5g-edge |
| Type | kubernetes.io/dockerconfigjson |

The Helm deployment references this Secret through
imagePullSecrets.

The token value is never included in the Helm values
or committed to Git.

### 8.4 Validation

A temporary Pod named edge-registry-test was created.

Its imagePullPolicy was set to Always to validate
registry retrieval.

The Pod was isolated from the existing Edge Service
selector.

Observed results:

| Verification | Result |
|---|---|
| Registry authentication | PASS |
| Image download | PASS |
| Download duration | 39.985 seconds |
| Image size | 62760905 bytes |
| Container startup | PASS |
| Application health | HTTP 200 |
| Pod readiness | 1/1 |
| Restarts | 0 |

The temporary Pod was removed after evidence
collection.

The original Edge application remained available
at the immediate post-cleanup health check.

### 8.5 Credential Lifecycle

The read-only token is temporary.

It must be renewed before expiration if continued
registry access is required.

It must be revoked when the laboratory is dismantled.

Registry credentials must not appear in screenshots,
Git commits, public reports or shared command logs.

## 9. INC-6-07 — Initial Readiness Probe Failures

### 9.1 Observed Symptoms

The temporary registry validation Pod initially
reported readiness probe connection failures.

The application subsequently completed startup and
returned HTTP 200 from the health endpoint.

The Pod became Ready without container restarts.

### 9.2 Interpretation

Initial readiness failures occurred while the
application was starting.

These transient failures did not prevent successful
validation.

A readiness probe failure does not by itself
restart a Kubernetes container.

The final Edge Helm deployment additionally
configures a startup probe to accommodate initial
application startup.

### 9.3 Final Status

No application correction was required for the
initial temporary Pod readiness failures.

Later readiness timeouts associated with temporary
node instability are recorded separately.

## 10. INC-6-08 — Temporary Kubernetes NodeNotReady

### 10.1 Observed Symptoms

During preparation of the Argo CD migration,
the existing Edge Deployment temporarily became
unavailable.

The Edge Service health request failed.

The free5GC Argo CD Application temporarily
reported Progressing.

The new Edge Argo CD Application had not yet been
registered or synchronized.

Therefore, the incident preceded application of
the new GitOps configuration.

### 10.2 Diagnostic Evidence

Subsequent Kubernetes events included:

- Edge readiness probe timeouts.
- Edge liveness probe timeout.
- NodeNotReady warnings.
- Cancellation of a pending Pod eviction.

The K3s node subsequently returned to Ready.

### 10.3 Recovery

No manual container restart or infrastructure
reconfiguration was performed.

The node and applications recovered.

Observed recovered state:

| Resource | Result |
|---|---|
| K3s node | Ready |
| free5GC Pods | 12/12 Ready |
| free5GC Application | Synced / Healthy |
| Edge Pod | 1/1 Ready |
| Edge container restarts | 0 |
| Edge health endpoint | HTTP 200 |

The existing Edge Pod retained its identity.

### 10.4 Conclusion

The incident confirms temporary node-level
availability instability.

The exact infrastructure root cause was not proven.

The successful recovery permitted continuation
of the controlled Argo CD migration.

## 11. INC-6-09 — Migration from Helm to Argo CD

### 11.1 Context

The Edge application was initially installed
manually using Helm.

The objective was to adopt the existing Deployment
and Service into Argo CD without changing the
network endpoint used by the vehicles.

### 11.2 Identified Risks

Deleting or uninstalling the original Helm release
could remove the existing Service.

Recreating the Service could result in allocation
of a different ClusterIP.

This would invalidate the configured Edge endpoint
used by the vehicle agents.

Independent Helm and Argo CD management could
also create conflicting resource configuration.

### 11.3 Migration Strategy

The following procedure was selected:

1. Validate the GHCR image independently.
2. Preserve the existing Helm resource names.
3. Preserve the Service selector.
4. Preserve the Deployment selector.
5. Preserve the target namespace.
6. Configure an immutable image digest.
7. Register the Argo CD Application.
8. Review live and desired differences.
9. Perform a controlled synchronization.
10. Verify resource identity and application health.

Prune, Force and Replace were not enabled for the
initial synchronization.

The original Helm release was not uninstalled.

### 11.4 Expected Deployment Interruption

The Edge Deployment uses a single replica and
the Recreate deployment strategy.

Changing the container image replaces the
existing Pod.

A temporary interruption is expected during this
operation.

The in-memory vehicle and event state is also
reset after Pod replacement.

Integration evidence was collected before the
migration.

### 11.5 Service Preservation

Before migration:

    ClusterIP: 10.43.250.218
    UID: d49e9012-b3e6-4e44-b832-6e19a7be55c7

After migration:

    ClusterIP: 10.43.250.218
    UID: d49e9012-b3e6-4e44-b832-6e19a7be55c7

The unchanged UID confirms that the original
Service was preserved.

The Deployment successfully rolled out revision 3.

Argo CD resource tracking was verified.

Both Argo CD applications reported Synced and
Healthy.

### 11.6 Post-Migration Validation

A new single-vehicle integration experiment was
performed using CAR-01.

The vehicle established a baseline PDU session
with source address 10.61.0.10.

The Edge application received telemetry and
safety position updates through the existing
Service endpoint.

Final recorded counters:

| Parameter | Value |
|---|---|
| Telemetry successful | 451 |
| Safety successful | 451 |
| Total successful requests | 902 |
| Recorded errors | 0 |
| Recorded duration | Approximately 225 seconds |

Controlled vehicle termination completed
successfully.

### 11.7 Management Rule

The historical Helm release record remains present.

The Edge Deployment and Service must now be
managed through Argo CD.

Independent Helm upgrades or Helm uninstallation
must not be performed against these resources.

## 12. INC-6-10 — GitHub Actions Runtime Warning

### 12.1 Observation

The first successful GHCR publication workflow
reported a Node.js 20 deprecation warning.

The warning concerned the runtime dependencies
of:

- actions/checkout@v4
- actions/setup-python@v5

### 12.2 Impact

The workflow completed successfully.

The Edge tests, Docker build, smoke test, registry
authentication and image publication succeeded.

The warning did not prevent deployment.

### 12.3 Remaining Maintenance

The affected GitHub Actions versions should
be reviewed and upgraded to suitable supported
versions when appropriate.

Any upgrade must be validated before changing
the working CI configuration.

This maintenance item was not required to
complete the Phase 6 functional integration.

## 13. Evidence Inventory

The following directories contain operational
evidence collected during the integration.

### 13.1 VM1 — Initial Integration

    ~/auto5g-phase6/evidence/

Relevant evidence includes:

- CAR-01 vehicle state.
- CAR-01 application events.
- Edge application logs.
- AMF, SMF and UPF logs.
- GTP-U packet capture.

### 13.2 VM1 — Successful Two-Vehicle Experiment

    ~/auto5g-phase6/evidence/dual-run-2/

Files include:

- edge-status.txt
- edge.log
- events.json
- free5gc-status.txt
- snapshots.log
- vehicles-final.json

### 13.3 VM1 — GitOps Validation

    ~/auto5g-phase6/evidence/gitops/

Files include:

- argocd-edge-final.yaml
- argocd-final-status.txt
- deployment-before-argocd.yaml
- deployment-after-argocd.yaml
- service-before-argocd.yaml
- service-after-argocd.yaml
- edge-final-health.json
- edge-final-status.txt
- free5gc-final-status.txt
- image-digest.txt
- registry-test-description.txt
- registry-test-status.txt
- registry-test.log

### 13.4 VM1 — Post-GitOps Smoke Test

    ~/auto5g-phase6/evidence/gitops-smoke/

Files include:

- argocd-status.txt
- edge.log
- events.json
- free5gc-status.txt
- vehicles-active.json

### 13.5 VM2 — Post-GitOps Smoke Test

    ~/auto5g-phase6/evidence/gitops-smoke/

Files include:

- gnb.log
- car01.log

Raw operational evidence is maintained separately
from the documentation.

Logs and packet captures must be reviewed before
publication to avoid exposing private subscriber
configuration or credentials.

## 14. Operational Recovery Checklist

### 14.1 Before an Experiment

- Verify that the K3s node is Ready.
- Verify free5GC Pod readiness.
- Verify Edge Pod readiness.
- Verify both Argo CD Application statuses.
- Verify the Edge health endpoint.
- Check gNB connectivity.
- Check that no unintended UE processes remain.
- Check that no residual vehicle routing rules remain.
- Prepare a dedicated evidence directory.

### 14.2 During an Experiment

- Monitor UE registration and PDU establishment.
- Verify assigned UE source addresses.
- Verify source-bound Edge connectivity.
- Monitor agent success and error counters.
- Monitor Edge application logs.
- Record timestamps and application events.
- Avoid interpreting application request counters
  as direct network packet loss measurements.

### 14.3 After an Experiment

- Save vehicle state and application events.
- Save relevant application and network logs.
- Terminate vehicle launchers using controlled SIGTERM.
- Verify UE and agent termination.
- Verify TUN interface cleanup.
- Verify policy routing cleanup.
- Verify routing journal cleanup.
- Confirm infrastructure health before continuing.

## 15. Remaining Limitations

| Limitation | Treatment |
|---|---|
| Intermittent virtual infrastructure instability | Documented |
| Radio recovery behavior | Not fully characterized |
| Variable PDU establishment time | Bounded startup timeout |
| Abrupt interruption cleanup | Manual recovery available |
| Startup synchronization integration | PR #13 pending |
| In-memory Edge state | Single replica and evidence preservation |
| Manual Argo CD synchronization | Intentional laboratory control |
| Differentiated network slicing | Deferred to Phase 7 |
| QoS enforcement and performance | Deferred to Phase 8 |

The functional integration is validated within the
observed successful experiments.

Long-duration stability and deterministic latency
have not been established.

## 16. Lessons Learned

Phase 6 demonstrates several engineering practices:

- Separate application defects from infrastructure
  availability problems.
- Validate individual components before integration.
- Use source-bound network tests.
- Preserve operational evidence before restarting.
- Automate bounded startup and cleanup operations.
- Distinguish functional success from performance
  guarantees.
- Validate container images before deploying them.
- Separate publication and retrieval credentials.
- Preserve Kubernetes resource identity during
  deployment management migration.
- Keep desired configuration versioned in Git.

## 17. Conclusion

The incidents encountered during Phase 6 were
investigated through application logs, network
observations, Kubernetes events and controlled
integration tests.

The successful two-vehicle experiment established
the functional collision avoidance baseline.

The final GitOps migration preserved the existing
Edge Service and deployed the validated private
container image.

The subsequent single-vehicle smoke test recorded
902 successful position requests with no reported
errors at the final checkpoint.

Controlled shutdown and routing cleanup were
successfully validated.

The remaining infrastructure limitations are
documented and must be considered during the
network slicing and QoS evaluation phases.
