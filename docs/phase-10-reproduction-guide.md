# Phase 10 — Reproduction Guide

## 1. Prerequisites

- Operational free5GC with two-slice configuration.
- UERANSIM v3.3.0.
- Twenty uniquely identified experimental subscribers.
- Python 3, PyYAML, iperf3 and iproute2.
- A controlled shared 10 Mbit/s bottleneck.
- Two PDU sessions per UE.

## 2. Subscriber provisioning

Use qos/scalability/provision-ues.js against the laboratory
MongoDB instance to create the additional test subscribers.

The script requires the existing CAR-01 two-slice profile.
Do not rerun it when the target subscribers already exist.

The script does not contain literal authentication keys,
but it clones authentication parameters from the laboratory profile.

This is restricted to isolated experimental environments.
Production subscribers must use independently managed credentials.

## 3. UE configuration

Generate twenty private UE YAML configurations using
the existing two-slice templates.

Each UE must have:

- A unique IMSI matching its subscription.
- A unique TUN interface prefix.
- A Safety PDU session.
- A Telemetry PDU session.

Store these configurations outside the Git repository.

## 4. Deployment and measurement

The archived scripts assume the original laboratory paths:

- Core VM address: 192.168.56.10
- RAN working directory: /home/projet/auto5g-phase10
- UERANSIM binary: /home/projet/auto5g-lab/UERANSIM/build/nr-ue
- UDP server ports: 5301 to 5320

Start the two-slice gNB.

Start one iperf3 server per UE on the Core VM.

On the RAN VM, progressively start the UEs using
start-ues.sh.

Verify that the expected number of registrations and PDU
interfaces is present before running configure-routes.sh.

Run benchmark.sh for the progressive 5, 10 and 20 UE
conditions.

Each condition generates concurrent UDP Telemetry flows
and Safety ICMP probes.

Run analyse.py to generate the initial summary CSV.

## 5. Corrective configuration and retest

Apply the V3 SMF resource values defined in:

    gitops/environments/slicing-qos/values.yaml

Confirm Kubernetes readiness and PFCP association.

Wait for all twenty UEs and forty PDU interfaces before
starting stability-test.sh.

Use analyse-retest.py to process the sixty-second retest.

Monitor SMF and UPF CPU, memory and restart counters
during and after traffic generation.

## 6. Cleanup

Stop experimental UE processes and the gNB.

Remove only routing rules and tables created for this phase.

Stop the dedicated experimental iperf3 servers.

Retain or remove the additional test subscribers according
to the laboratory reproduction requirements.

Preserve the result archives separately from private
authentication material.

## 7. Reproducibility limitations

The archived scripts reflect the original experimental
environment and require path adaptation on other systems.

Use separate output directories for repeated runs to
preserve previous measurements.
