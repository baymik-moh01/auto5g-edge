# Phase 6 — Validation Results and Experimental Metrics

## 1. Purpose

This document presents the validation methodology,
experimental results and acceptance criteria for Phase 6
of the Auto5G Edge project.

Phase 6 validates the integration of simulated autonomous
vehicles with the existing 5G Standalone infrastructure,
the Edge application and its DevOps deployment architecture.

The results distinguish:

- Component-level validation.
- Local container integration.
- Actual 5G network integration.
- Successful and unsuccessful experiments.
- Container registry validation.
- GitOps deployment validation.
- Post-deployment functional regression testing.

## 2. Validation Scope

| Validation area | Objective |
|---|---|
| Edge application | Verify API and application behavior |
| Vehicle agents | Verify simulation and command processing |
| UERANSIM | Verify UE registration and PDU sessions |
| Linux networking | Verify source-based routing |
| 5G user plane | Verify application traffic transport |
| Collision avoidance | Verify risk detection and control commands |
| Kubernetes | Verify application deployment and health |
| CI | Verify automated tests and image building |
| GHCR | Verify image publication and retrieval |
| GitOps | Verify Argo CD reconciliation |
| Lifecycle | Verify controlled shutdown and cleanup |

Network slicing and differentiated QoS enforcement
are outside the Phase 6 validation scope.

## 3. Experimental Environment

### 3.1 Software Versions

| Component | Version |
|---|---|
| Guest operating system | Ubuntu Server 24.04 |
| K3s | v1.34.13+k3s1 |
| free5GC | v4.2.2 |
| UERANSIM | v3.3.0 |
| Helm | v3.19.0 |
| Argo CD | v3.6.3 |
| gtp5g | v0.9.16 |
| Linux kernel during integration | 6.8.0-155 |
| Edge Python version | 3.14 |
| Vehicle Python version | 3.12 |

### 3.2 Infrastructure

The experiments use two virtual machines.

| Parameter | VM1 — 5g-core | VM2 — 5g-ran |
|---|---|---|
| Host-only IP | 192.168.56.10 | 192.168.56.20 |
| Function | Core and Edge | RAN and vehicles |
| vCPU allocation during investigation | 4 | 2 |
| RAM allocation during investigation | 12 GB | 3 GB |

The virtual machines run on a Windows workstation.

Intermittent virtualized infrastructure instability
was observed during integration.

### 3.3 Network Configuration

| Parameter | Value |
|---|---|
| PLMN | 001/01 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| UE address pool | 10.61.0.0/16 |
| Edge Service | 10.43.250.218:8000 |
| AMF endpoint | 192.168.56.10:31412/SCTP |
| N3 transport | GTP-U |
| N4 transport | PFCP |

Both logical vehicle traffic streams use the same
baseline PDU session.

## 4. Validated Source Revisions

| Component | Revision |
|---|---|
| Vehicle integration | a4d6b62 |
| Edge implementation | 444a1cf |
| Historical combined integration | fa84fdb |
| Edge merge | 9bee7e9 |
| Helm chart integration | 1e5cc9a |
| GHCR CI implementation | b21d0b9 |
| GHCR image source revision | 4265f58 |
| Argo CD configuration | 74f8715 |
| GitOps synchronization revision | be42135 |

The successful synchronized two-vehicle experiment
used an additional locally modified vehicle launcher.

PR #13 remained open when these results were documented.

The tested vehicle integration must not be interpreted
as fully merged into main.

## 5. Validation Methodology

### 5.1 Functional Validation

Functional tests verify that a required operation
completes successfully.

Examples:

- UE registration.
- PDU session establishment.
- Application health response.
- Vehicle state update.
- Command reception.
- Command completion.
- Routing cleanup.

### 5.2 Application Request Counters

The vehicle agent maintains cumulative counters
for telemetry and safety position requests.

The observed application success rate is calculated as:

    Successful requests
    ------------------------------------ x 100
    Successful requests + Failed requests

The reported counters are taken from the last available
periodic agent checkpoints.

Additional requests may occur between a final recorded
checkpoint and actual process termination.

Command polling and acknowledgement traffic are not
included in the telemetry and safety totals unless
explicitly stated.

### 5.3 Performance Interpretation

HTTP application success rates are not equivalent
to network packet delivery ratios.

The tests do not establish:

- Precise one-way network latency.
- Guaranteed maximum round-trip latency.
- Network jitter.
- Sustained throughput capacity.
- Production availability.
- Deterministic QoS enforcement.

These metrics require dedicated experiments during
subsequent phases.

## 6. Validation Test Matrix

| ID | Validation | Result |
|---|---|---|
| V6-01 | Edge unit tests | PASS |
| V6-02 | Independent Edge behavior checks | PASS |
| V6-03 | Vehicle integration tests | PASS |
| V6-04 | Routing and lifecycle validation | PASS |
| V6-05 | Local container application startup | PASS |
| V6-06 | Local two-agent integration | PASS |
| V6-07 | Historical Edge Helm deployment | PASS |
| V6-08 | Initial extended single-vehicle run | PARTIAL |
| V6-09 | Initial synchronized startup attempts | FAIL |
| V6-10 | Successful two-vehicle integration | PASS |
| V6-11 | Collision command lifecycle | PASS |
| V6-12 | Controlled two-vehicle shutdown | PASS |
| V6-13 | GitHub Actions validation | PASS |
| V6-14 | GHCR image publication | PASS |
| V6-15 | Private registry image retrieval | PASS |
| V6-16 | Helm registry configuration | PASS |
| V6-17 | Argo CD Application registration | PASS |
| V6-18 | Argo CD synchronization | PASS |
| V6-19 | Existing Service preservation | PASS |
| V6-20 | Running image digest verification | PASS |
| V6-21 | Post-GitOps single-vehicle regression | PASS |
| V6-22 | Post-GitOps controlled shutdown | PASS |
| V6-23 | Official synchronization correction merge | PENDING |

## 7. Edge Application Validation

### 7.1 Automated Tests

The Edge implementation was reviewed at revision
444a1cf.

The automated Python test suite completed successfully.

| Metric | Result |
|---|---|
| Tests executed | 12 |
| Tests passed | 12 |
| Tests failed | 0 |

The independent review also executed additional
application behavior checks.

Twelve additional assertions passed.

### 7.2 Validated Application Behavior

The reviewed behavior included:

- Vehicle state creation and updates.
- Telemetry and safety position processing.
- Sequence handling.
- Active vehicle tracking.
- Collision risk detection.
- Vehicle control command creation.
- Command reception acknowledgements.
- Command completion acknowledgements.
- Duplicate acknowledgement handling.
- Conflicting acknowledgement rejection.
- Dashboard state consistency.

### 7.3 Command Lifecycle

The application supports command acknowledgement states
including RECEIVED and COMPLETED.

The successful integration scenarios demonstrated
the transition from command creation to reception
and completion.

The implementation does not establish a certified
real-time safety control mechanism.

## 8. Vehicle Integration Validation

### 8.1 Automated Test Suite

The vehicle integration contribution was reviewed
at revision a4d6b62.

| Metric | Result |
|---|---|
| Automated tests | 72 |
| Passed | 72 |
| Failed | 0 |
| Review execution duration | 10.52 seconds |

The VM2 integration environment subsequently executed
the same 72-test suite successfully.

Observed execution duration on VM2:

    13.98 seconds

A non-blocking dependency warning was observed.

### 8.2 Additional Independent Checks

| Validation category | Successful checks |
|---|---|
| Recovery checks | 4/4 |
| Routing checks | 6/6 |
| Lifecycle checks | 3/3 |

These checks validated the reviewed routing and
lifecycle implementation under the selected test
conditions.

### 8.3 Remaining Review Requirement

The optional synchronized vehicle startup mechanism
was requested after the actual two-vehicle experiment.

The local correction was validated successfully.

The official PR #13 synchronization correction,
documentation and associated validation tests
remain pending.

## 9. Local Container Integration

### 9.1 Objective

Validate application interaction independently of
the 5G network before deploying the Edge image
to Kubernetes.

### 9.2 Environment

The Edge application ran inside a local Docker
container on the development workstation.

Two Python vehicle agents communicated directly
with the application.

This experiment did not traverse free5GC or
UERANSIM.

### 9.3 Results

| Parameter | Result |
|---|---|
| Approximate test duration | 30 seconds |
| Successful position requests | 244 |
| Reported position request errors | 0 |
| Collision risk detection | Successful |
| Control commands | 2 |
| Command acknowledgements | 4 |
| Application events | 7 |

The observed command sequence included:

- SLOW_DOWN.
- RESUME.

This experiment validated the application logic
before introducing the 5G transport path.

It must not be presented as a 5G network test.

## 10. Historical Kubernetes Deployment Validation

### 10.1 Image Preparation

The initial Edge image was built locally and
exported as a TAR archive.

Historical archive:

    edge-444a1cf.tar

Historical archive SHA256 checksum:

    47f145abec1641d068039a5c6014392f2a095490154fe2dd0479b2bcf9db70a3

The archive was transferred to VM1 and verified
before import into the K3s container runtime.

### 10.2 Deployment Results

| Verification | Result |
|---|---|
| Archive checksum | PASS |
| Container runtime import | PASS |
| Helm chart lint | PASS |
| Helm installation | PASS |
| Edge Pod startup | PASS |
| Edge Service creation | PASS |
| Health endpoint | HTTP 200 |
| UPF namespace connectivity | PASS |

The Edge Service was assigned the address:

    10.43.250.218

This endpoint was subsequently used by the
vehicle integration experiments.

## 11. Initial Single-Vehicle Experiment

### 11.1 Objective

Validate application communication through an
actual UE PDU session.

### 11.2 Observed Behavior

CAR-01 successfully established its baseline
PDU session and initially transmitted application
traffic.

The experiment subsequently experienced a
radio link failure.

The original application communication was not
restored during that run.

### 11.3 Recorded Application Counters

| Stream | Successful | Failed | Total |
|---|---|---|---|
| Telemetry | 436 | 65 | 501 |
| Safety | 434 | 63 | 497 |
| Total | 870 | 128 | 998 |

Observed aggregate application success rate:

    870 / 998 x 100 = 87.17 percent

### 11.4 Interpretation

The experiment demonstrated that the application
could communicate through the 5G user plane.

However, the extended connectivity test did not
complete without errors.

Classification:

    PARTIAL FUNCTIONAL SUCCESS

The failed portion of this experiment is retained
in the validation results.

## 12. GTP-U Traffic Observation

### 12.1 Capture Results

A packet capture was collected during the initial
single-vehicle experiment.

| Parameter | Observation |
|---|---|
| Total captured N3 packets | 9448 |
| Uplink packets | 4726 |
| Downlink packets | 4722 |
| Capture drops | 0 |

Historical capture SHA256 checksum:

    eb8fc26f0e020afdbdd547d69c6bc3ee94cb5c73017bb31633fe25ace38abfad

### 12.2 Interpretation

The capture demonstrates traffic activity on the
N3 GTP-U interface.

The observed difference between uplink and downlink
packet counts must not be interpreted as network
packet loss.

The captured directions may contain different
traffic types and quantities.

Zero capture drops indicates that the capture
process did not report dropped capture packets.

It does not demonstrate zero end-to-end network
packet loss.

## 13. Initial Two-Vehicle Integration Attempts

### 13.1 Objective

Establish two baseline UE PDU sessions and
coordinate application startup.

### 13.2 Observed Failures

Initial attempts encountered:

- Radio link failure.
- Delayed PDU session establishment.
- Loss of UE context.
- AMF selection failure during recovery.
- Synchronization timeout.

CAR-02 successfully established a baseline PDU
session during one of these attempts.

CAR-01 did not complete the required network
preparation.

The shared startup barrier was not released.

### 13.3 Recovery

A fresh gNB process was started.

CAR-02 was launched first.

CAR-01 was launched approximately 15 seconds later.

The application agents remained blocked until both
vehicles completed their source-bound connectivity
checks.

This procedure produced a successful experiment.

The startup order is an observed successful operating
condition, not a proven root-cause correction.

## 14. Successful Two-Vehicle Integration

### 14.1 Experiment Identification

Date:

    17 December 2026

Evidence directory:

    ~/auto5g-phase6/evidence/dual-run-2/

The Edge application used the historical manual
Kubernetes deployment.

The vehicles used the locally validated synchronized
launcher.

### 14.2 Network Preparation Timeline

| Time | Observation |
|---|---|
| 13:46:37.167 | gNB NG Setup successful |
| 13:47:04 | CAR-02 registration observed |
| 13:47:07.403 | CAR-02 PDU session established |
| 13:47:19 | CAR-01 registration observed |
| 13:47:38.019 | CAR-01 PDU session established |
| 13:47:39.685Z | Shared startup gate released |

Both vehicles were prepared before application
agent execution.

### 14.3 Vehicle Network Configuration

| Parameter | CAR-01 | CAR-02 |
|---|---|---|
| UE source IP | 10.61.0.9 | 10.61.0.7 |
| TUN interface | car01tun0 | car02tun0 |
| Routing table | 2001 | 2003 |
| Baseline PDU session | Established | Established |
| Source-bound health | HTTP 200 | HTTP 200 |

The UE addresses were distinct.

Both vehicles communicated with the same Edge
Service endpoint.

### 14.4 Application Traffic Results

The last recorded CAR-01 checkpoint was:

    13:51:55.655

The last recorded CAR-02 checkpoint was:

    13:51:55.082

| Vehicle | Telemetry OK | Safety OK | Total OK | Errors |
|---|---|---|---|---|
| CAR-01 | 512 | 512 | 1024 | 0 |
| CAR-02 | 511 | 511 | 1022 | 0 |
| Total | 1023 | 1023 | 2046 | 0 |

Observed aggregate application request success rate:

    2046 / 2046 x 100 = 100 percent

Approximate interval from synchronization release
to the last recorded checkpoint:

    256 seconds

This represents approximately 4 minutes and
16 seconds of observed successful application
traffic.

The counters do not include command polling
or acknowledgement requests.

### 14.5 Final Vehicle State

| Parameter | CAR-01 | CAR-02 |
|---|---|---|
| Final X position | 200 m | 100 m |
| Final Y position | 100 m | 200 m |
| Final speed | 0 m/s | 0 m/s |
| Direction | EAST | NORTH |
| Final status | STOPPED | STOPPED |
| Telemetry active | True | True |
| Safety active | True | True |

Both vehicles reached their simulation boundaries.

The active stream flags were observed while
the agents were still transmitting.

They are not direct measurements of radio-link
quality.

## 15. Collision Avoidance Validation

### 15.1 Initial Scenario

The vehicles start from perpendicular road directions.

| Parameter | CAR-01 | CAR-02 |
|---|---|---|
| Start position | (20,100) | (100,20) |
| Direction | EAST | NORTH |
| Initial speed | 10 m/s | 10 m/s |
| Intersection | (100,100) | (100,100) |

The synchronization barrier coordinates the
application agent startup.

### 15.2 Observed Event Sequence

| Event | Time | Observation |
|---|---|---|
| EV1 | 13:47:43 | COLLISION_RISK |
| EV2 | 13:47:43 | CMD001 SLOW_DOWN created |
| EV3 | 13:47:43 | CMD001 received |
| EV4 | 13:47:44 | CMD001 completed |
| EV5 | 13:47:48 | CMD002 RESUME created |
| EV6 | 13:47:48 | CMD002 received |
| EV7 | 13:47:52 | CMD002 completed |

The collision risk event reported estimated
intersection arrival times of approximately
4.9 seconds for both vehicles.

### 15.3 Command Results

| Command | Vehicle | Reception | Completion |
|---|---|---|---|
| CMD001 SLOW_DOWN | CAR-01 | Successful | Successful |
| CMD002 RESUME | CAR-01 | Successful | Successful |

Observed totals:

- Two control commands.
- Four command acknowledgements.
- Seven application events.
- Zero recorded acknowledgement errors.

CAR-02 did not receive a control command during
this scenario.

### 15.4 Timing Interpretation

The event timestamps are recorded at second-level
resolution.

The same-second creation and reception timestamps
do not establish zero transmission latency.

The command completion intervals also include
application processing and vehicle motion behavior.

They must not be presented as measured 5G
network round-trip latency.

### 15.5 Result

    PASS — BASELINE COLLISION SCENARIO

The experiment demonstrates application-level
collision risk detection and delivery of the
expected control command lifecycle.

It does not establish safety guarantees for
physical autonomous vehicles.

## 16. Controlled Two-Vehicle Shutdown

Both synchronized vehicle launchers were stopped
using controlled SIGTERM.

| Verification | Result |
|---|---|
| CAR-01 agent terminated | PASS |
| CAR-02 agent terminated | PASS |
| CAR-01 UE terminated | PASS |
| CAR-02 UE terminated | PASS |
| TUN interfaces removed | PASS |
| Vehicle routing rules removed | PASS |
| Vehicle routing journals removed | PASS |
| gNB retained | PASS |

The controlled shutdown was preferred over
interrupting a foreground logging pipeline.

A previous interrupted experiment required
manual residual routing cleanup.

This earlier failure remains documented in the
incident report.

## 17. CI and Container Publication

### 17.1 Pull Request Validation

PR #16 introduced the Edge Helm chart and the
GHCR publication workflow.

| Check | Result |
|---|---|
| Helm lint | PASS |
| Helm template rendering | PASS |
| Actionlint | PASS |
| Git whitespace validation | PASS |
| 5G Core CI | PASS |
| Edge CI | PASS |
| Merge conflicts | None |

The pull request completed both GitHub Actions
checks successfully.

### 17.2 First Main Branch Publication

Following the merge of PR #16, the main branch
workflow executed successfully.

| Pipeline stage | Observed duration |
|---|---|
| Checkout | 2 seconds |
| Dependency installation | 9 seconds |
| Edge tests | 2 seconds |
| Image build | 13 seconds |
| Smoke test | 1 second |
| GHCR authentication | 1 second |
| Image publication | 13 seconds |
| Overall workflow | 47 seconds |

The overall workflow duration includes execution
overhead and additional setup or cleanup steps.

The first published image used source revision:

    4265f58bb0839a1b53067c8d53f48b14eb98b472

### 17.3 CI Warning

A Node.js 20 deprecation warning was reported
for the selected GitHub Actions versions.

The warning did not prevent successful testing,
image building or publication.

It remains a non-blocking maintenance item.

## 18. Private Registry Validation

### 18.1 Registry Configuration

| Parameter | Value |
|---|---|
| Registry | ghcr.io |
| Package | auto5g-edge |
| Visibility | Private |
| Retrieval credential | read:packages PAT |
| Kubernetes Secret | ghcr-pull-secret |
| Namespace | auto5g-edge |

The token value was not committed to Git.

### 18.2 Temporary Pod Results

The published image was validated independently
before modifying the operational Edge Deployment.

| Verification | Result |
|---|---|
| Registry authentication | PASS |
| Private image retrieval | PASS |
| Image download duration | 39.985 seconds |
| Image size | 62760905 bytes |
| Pod readiness | 1/1 |
| Container restarts | 0 |
| Application health | HTTP 200 |

The image size corresponds to approximately
59.85 MiB.

Two initial readiness probe failures were
observed before application startup completed.

The Pod subsequently became Ready without
container restarts.

### 18.3 Validated Image Digest

    sha256:e126d4b6160a84c5fe1ac223b14c9c12ad5f0defc1f9dd5864fd4e41ba7701d9

The temporary Pod was deleted after evidence
collection.

The registry Secret was retained for the final
Edge deployment.

## 19. Helm GitOps Configuration Validation

PR #17 introduced:

- Helm image digest support.
- imagePullSecrets support.
- Environment-specific Edge values.
- Dedicated Edge Argo CD Application.

| Verification | Result |
|---|---|
| Helm lint — registry configuration | PASS |
| Helm lint — local image configuration | PASS |
| Helm template rendering | PASS |
| Relative values path | PASS |
| Image digest reference | PASS |
| Registry Secret reference | PASS |
| Existing Service selector | Preserved |
| Existing Deployment selector | Preserved |
| Git whitespace validation | PASS |
| GitHub Actions | 3/3 successful |

PR #17 was merged successfully.

## 20. Argo CD Reconciliation

### 20.1 Application Registration

The Edge Application was registered using the
approved Git configuration.

Before synchronization:

| Application | Sync | Health |
|---|---|---|
| free5gc | Synced | Healthy |
| auto5g-edge | OutOfSync | Healthy |

The Edge Application detected the existing
Deployment and Service.

The desired configuration referenced the
validated GHCR image.

No repository or manifest generation error
was reported.

### 20.2 Synchronization

The first synchronization was performed manually.

Prune, Force and Replace were not enabled.

The synchronization completed successfully at:

    17 December 2026, 15:10:57 UTC

Synchronized Git revision:

    be42135dc5ed68bf4ff97ed56455a61914f8fd61

The existing Edge Pod was replaced as expected.

## 21. Final GitOps Deployment Validation

### 21.1 Resource Health

| Resource | Result |
|---|---|
| K3s node | Ready |
| free5gc Application | Synced / Healthy |
| auto5g-edge Application | Synced / Healthy |
| free5GC Pods | 12/12 Ready |
| Edge Pod | 1/1 Ready |
| Edge container restarts | 0 |
| Edge Deployment rollout | Successful |
| Edge health endpoint | HTTP 200 |

Observed new Edge Pod:

    auto5g-edge-f9d7b6488-hvmpm

Observed Pod IP:

    10.42.0.127

### 21.2 Running Image Verification

Both the Deployment image reference and the
running Pod image identifier matched:

    ghcr.io/baymik-moh01/auto5g-edge@sha256:e126d4b6160a84c5fe1ac223b14c9c12ad5f0defc1f9dd5864fd4e41ba7701d9

Classification:

    PASS — EXPECTED IMAGE DEPLOYED

### 21.3 Service Preservation

| Parameter | Before | After |
|---|---|---|
| Service name | auto5g-edge | auto5g-edge |
| ClusterIP | 10.43.250.218 | 10.43.250.218 |
| Port | 8000 | 8000 |
| Service type | ClusterIP | ClusterIP |

Service UID before and after migration:

    d49e9012-b3e6-4e44-b832-6e19a7be55c7

The unchanged UID demonstrates that the original
Service was preserved rather than recreated.

No vehicle endpoint modification was required.

### 21.4 Resource Tracking

The Edge Deployment included the following
Argo CD resource tracking annotation:

    auto5g-edge:apps/Deployment:auto5g-edge/auto5g-edge

This confirms Argo CD resource tracking after
the migration.

## 22. Post-GitOps Functional Regression Test

### 22.1 Objective

Verify that replacing the historical locally
imported Edge image with the GHCR-based GitOps
deployment preserves application communication
through the 5G user plane.

This test uses one simulated vehicle.

It is not a repetition of the complete
two-vehicle collision avoidance experiment.

### 22.2 Initial State

Before vehicle startup:

- Edge health endpoint returned HTTP 200.
- Vehicle list was empty.
- Event list was empty.
- Both Argo CD Applications were Healthy.
- No residual UE processes were present.
- No residual vehicle routing rules were present.

### 22.3 Connection Timeline

| Time | Observation |
|---|---|
| 15:23:20.546 | SCTP connection established |
| 15:23:20.574 | NG Setup successful |
| 15:23:35.272 | RRC Setup |
| 15:23:37.856 | PDU session resource setup |
| 15:23:38.968 | CAR-01 application agent startup |
| 15:27:24.018 | Last recorded agent checkpoint |

The gNB was restarted before the experiment.

### 22.4 Vehicle Network Configuration

| Parameter | Value |
|---|---|
| Vehicle | CAR-01 |
| UE source IP | 10.61.0.10 |
| TUN interface | car01tun0 |
| Routing table | 2001 |
| Edge Service | 10.43.250.218:8000 |
| Edge Pod IP | 10.42.0.127 |
| Observed UPF Pod IP | 10.42.0.119 |

The agent source-bound connectivity test
returned HTTP 200.

The Edge logs showed application requests
arriving from the UPF Pod address.

### 22.5 Periodic Application Checkpoints

| Approximate elapsed time | Telemetry OK | Safety OK |
|---|---|---|
| 5 seconds | 10 | 10 |
| 15 seconds | 30 | 30 |
| 30 seconds | 61 | 61 |
| 60 seconds | 121 | 121 |
| 75 seconds | 151 | 151 |
| 120 seconds | 241 | 241 |
| 180 seconds | 361 | 361 |
| 225 seconds | 451 | 451 |

No telemetry or safety request errors were
reported at these checkpoints.

### 22.6 Final Application Counters

| Stream | Successful | Failed | Success rate |
|---|---|---|---|
| Telemetry | 451 | 0 | 100% |
| Safety | 451 | 0 | 100% |
| Total | 902 | 0 | 100% |

Observed duration:

    Approximately 225 seconds

The agent produced approximately four combined
successful position update requests per second.

This reflects the configured application
publication intervals.

It is not a measurement of maximum network
throughput.

### 22.7 Observed Vehicle State

At the supplied active vehicle snapshot:

| Parameter | Value |
|---|---|
| Vehicle | CAR-01 |
| Position | (200,100) |
| Speed | 0 m/s |
| Direction | EAST |
| Battery | 98.9% |
| State | STOPPED |
| Safety active | True |
| Telemetry active | True |
| Last command | None |

The vehicle stopped at the simulation boundary.

No collision avoidance command was expected
because only one vehicle was active.

### 22.8 Regression Result

    PASS — POST-GITOPS APPLICATION CONNECTIVITY

The application successfully received vehicle
traffic through the existing 5G user plane.

Both Argo CD Applications were Synced and
Healthy during the supplied validation checks.

The experiment did not independently revalidate
the complete two-vehicle command scenario after
GitOps migration.

## 23. Post-GitOps Lifecycle Validation

CAR-01 was stopped through controlled SIGTERM.

The observed final launcher messages were:

    Arret de CAR-01...
    CAR-01: routage supprime
    CAR-01 arrete.

| Verification | Result |
|---|---|
| Vehicle agent stopped | PASS |
| UE process stopped | PASS |
| TUN interface removed | PASS |
| Vehicle policy rules removed | PASS |
| Routing table 2001 cleaned | PASS |
| Routing journal removed | PASS |
| gNB retained | PASS |

Only the gNB process remained active.

The final policy routing configuration contained
the standard Linux routing rules.

## 24. Comparative Experiment Summary

| Experiment | Successful updates | Failed updates | Observed result |
|---|---|---|---|
| Local Docker integration | 244 | 0 | PASS |
| Initial extended 5G single-vehicle test | 870 | 128 | PARTIAL |
| Successful 5G two-vehicle test | 2046 | 0 | PASS |
| Post-GitOps 5G smoke test | 902 | 0 | PASS |

The experiments differ in duration, vehicle
count, deployment method and operating
conditions.

They are not controlled comparative network
performance experiments.

The request totals must not be used to claim
a quantitative improvement in 5G throughput
or reliability caused by GitOps.

GitOps changes the application deployment
and version management mechanism.

It does not inherently improve radio performance.

## 25. Infrastructure Limitations

The following observations must be considered
when interpreting the experimental results:

- CPU soft-lockup warnings inside VM1.
- Temporary Kubernetes NodeNotReady events.
- Intermittent application probe timeouts.
- Variable PDU session establishment delays.
- Radio link failures during initial experiments.
- Incomplete automatic recovery after one
  interrupted execution.

The infrastructure recovered sufficiently to
complete the successful integration tests.

The exact causal relationships between these
observations were not established.

The project retains the existing laboratory
environment without major workstation
reconfiguration.

## 26. Evidence Traceability

### 26.1 Initial Vehicle Experiment

VM1 evidence directory:

    ~/auto5g-phase6/evidence/

Relevant files:

- car01-vehicles.json
- car01-events.json
- car01-edge.log
- car01-amf.log
- car01-smf.log
- car01-upf.log
- car01-gtpu.pcap

### 26.2 Successful Two-Vehicle Experiment

VM1 evidence directory:

    ~/auto5g-phase6/evidence/dual-run-2/

| File | Evidence |
|---|---|
| edge-status.txt | Edge deployment status |
| edge.log | Application HTTP activity |
| events.json | Collision and command lifecycle |
| free5gc-status.txt | Core infrastructure status |
| snapshots.log | Vehicle state observations |
| vehicles-final.json | Final recorded vehicle state |

VM2 vehicle agent logs provide the reported
application counters and shutdown observations.

### 26.3 GitOps Deployment

VM1 evidence directory:

    ~/auto5g-phase6/evidence/gitops/

The thirteen collected files contain:

- Registry test Pod status.
- Registry test Pod description.
- Registry test logs.
- Running image digest.
- Deployment state before migration.
- Deployment state after migration.
- Service state before migration.
- Service state after migration.
- Argo CD Application status.
- Final Edge Application definition.
- Final Edge Pod status.
- free5GC status.
- Edge health response.

### 26.4 Post-GitOps Smoke Test

VM1 evidence directory:

    ~/auto5g-phase6/evidence/gitops-smoke/

| File | Evidence |
|---|---|
| vehicles-active.json | Active vehicle state |
| events.json | Application events |
| edge.log | HTTP request activity |
| argocd-status.txt | Application synchronization and health |
| free5gc-status.txt | Core Pod readiness |

VM2 evidence directory:

    ~/auto5g-phase6/evidence/gitops-smoke/

Files:

- gnb.log
- car01.log

Raw evidence must be sanitized before publication.

No authentication token, private subscriber key
or Kubernetes Secret data should be included.

## 27. Acceptance Criteria

| Criterion | Status |
|---|---|
| Edge automated validation | PASS |
| Vehicle automated validation | PASS |
| Local container integration | PASS |
| Source-bound 5G application traffic | PASS |
| Two simultaneous baseline PDU sessions | PASS |
| Collision detection scenario | PASS |
| SLOW_DOWN delivery and completion | PASS |
| RESUME delivery and completion | PASS |
| Kubernetes Edge deployment | PASS |
| CI image publication | PASS |
| Private registry access | PASS |
| Digest-based Helm deployment | PASS |
| Argo CD synchronization | PASS |
| Existing Service preservation | PASS |
| Post-GitOps functional regression | PASS |
| Controlled vehicle lifecycle | PASS |
| Official synchronized launcher integration | PENDING |
| Long-duration stability guarantee | NOT ESTABLISHED |
| Independent Safety slice | OUT OF SCOPE |
| Differentiated QoS enforcement | OUT OF SCOPE |

The successful functional acceptance criteria
are supported by the recorded experiments.

The pending repository integration must be
completed before formal Phase 6 closure.

## 28. Transition to Network Slicing

The validated baseline uses a shared PDU
session for both application traffic streams.

Phase 7 must introduce and validate independent
Telemetry and Safety sessions.

The next validation objectives include:

- Distinct S-NSSAI configurations.
- Distinct DNN configurations.
- Separate UE PDU sessions.
- Distinct assigned source addresses.
- Correct per-stream source binding.
- Independent source-based routing.
- Successful application connectivity through
  both configured slices.

Phase 8 will address differentiated QoS
configuration and controlled performance
evaluation.

The Phase 6 request success counters provide
functional reference observations.

They are not sufficient QoS baseline measurements
without additional controlled experiments.

## 29. Conclusion

Phase 6 successfully demonstrated application
integration between simulated vehicles, the 5G
Standalone infrastructure and the Edge server.

The synchronized two-vehicle experiment recorded
2046 successful position requests and demonstrated
the expected collision avoidance command lifecycle.

The Edge application was subsequently migrated
from a manually imported image to an authenticated,
digest-pinned GHCR deployment managed by Argo CD.

The post-GitOps single-vehicle experiment recorded
902 successful position requests with no reported
errors at the final checkpoint.

Controlled vehicle shutdown and routing cleanup
were successfully validated.

Earlier failures and infrastructure limitations
remain part of the experimental record.

The results establish a functional baseline for
network slicing and subsequent QoS evaluation,
without claiming production-grade availability
or deterministic network performance.
