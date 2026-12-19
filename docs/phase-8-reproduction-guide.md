# Phase 8 — Reproduction Guide

## 1. Prerequisites

- A functional Auto5G Edge deployment.
- Two synchronized Ubuntu Server virtual machines.
- Kubernetes, free5GC and Argo CD on VM1.
- UERANSIM and the vehicle agent environment on VM2.
- Two provisioned vehicle subscribers.
- Python with pandas and matplotlib for local analysis.
- iPerf3 installed on both virtual machines.

Follow the Phase 5, Phase 6 and Phase 7 reproduction guides
before starting this procedure.

## 2. Reference Revision

The reference experimental revision is:

9d4af4959de3627c405c089070eb43267b5d50c3

Deploy the corresponding configuration for each experiment.

| Configuration | GitOps application manifest |
|---|---|
| V1 | gitops/applications/free5gc-baseline-bottleneck.yaml |
| V2 | gitops/applications/free5gc-slicing-bottleneck.yaml |
| V3 | gitops/applications/free5gc-slicing-qos.yaml |

Each configuration must retain the shared 10 Mbps experimental
bottleneck.

## 3. Core Readiness

After switching configurations:

1. Synchronize the free5gc Argo CD application.
2. Wait for updated deployments and obsolete UPF pods to terminate.
3. Verify the SMF PFCP association with the current UPF.
4. Restart the SMF if it has retained an obsolete UPF address.
5. Verify the UPF traffic control hierarchy and packet classifiers.
6. Verify Edge health and the deployed Git revision.
7. Verify clock synchronization on both virtual machines.

Example inspection commands on VM1:

    sudo kubectl get pods -n free5gc -o wide
    sudo kubectl get applications -n argocd

    sudo kubectl exec -n free5gc \
        deployment/free5gc-free5gc-upf-upf -- \
        tc -s class show dev eth0

    curl -fsS http://10.43.250.218:8000/health

## 4. Measurement Servers

Use separate terminals on VM1:

    iperf3 -s -B 192.168.56.10 -p 5201

    iperf3 -s -B 192.168.56.10 -p 5202

Port 5201 is reserved for probe traffic.
Port 5202 is reserved for competing background traffic.

Verify that neither port is occupied by an incompatible
iperf3 service instance.

## 5. RAN Preparation

Start the gNB in baseline mode for V1 or two-slices mode for
V2 and V3.

Example on VM2:

    cd ~/auto5g-phase7

    UERANSIM_DIR="$HOME/auto5g-lab/UERANSIM" \
        bash ueransim/scripts/start_gnb.sh two-slices

Verify the NG Setup response before starting vehicle UEs.

The automated vehicle lifecycle scripts handle PDU session
discovery, routing configuration, synchronized release and cleanup.

## 6. Experiment Execution

The measurement scripts are described in qos/README.md and
qos/protocol.md.

Each main experiment uses:

- 120 seconds duration.
- 30 seconds warm-up.
- 1 Mbps UDP probe.
- ICMP and HTTP probes at 200 ms intervals.
- 15 Mbps UDP background load for loaded scenarios.
- CPU/RAM monitoring on both virtual machines.
- Edge command collection.

Run each condition three times.

| Configuration | Main scenarios |
|---|---|
| V1 | SL0 with 1 UE and 2 UEs; SL1 with 2 UEs |
| V2 | SL2-NL and SL2 with 2 UEs |
| V3 | SL3-NL and SL3 with 2 UEs |

The experimental batch wrappers coordinate Core and RAN
measurements, reset Edge state, synchronize startup and transfer
result files.

Record exactly the deployed configuration and Git revision in each
run's metadata.

## 7. TCP Measurements

Measure TCP throughput separately with two vehicles, without an
additional iPerf3 background load.

Run three repetitions of SL0, SL2-NL and SL3-NL.

TCP results must remain in a separate dataset from the main
UDP/RTT campaign.

## 8. Statistical Analysis

From the root of a workspace containing the raw experiment data:

    export MPLBACKEND=Agg

    python qos/analysis/analyse.py \
        --results-dir qos/results \
        --out-dir qos/analysis-output

    python qos/analysis/analyse.py \
        --results-dir qos/tcp-results \
        --out-dir qos/analysis-output-tcp

    python qos/analysis/plot_final.py

Verify both rejected.csv files before interpreting results.

Final figures are saved in qos/graphs/final by the plotting script.

## 9. Dataset Provenance

The 30 accepted experiments were archived on 19 December 2026.

Archive: phase8-final-results.tar.gz

SHA-256:

ad23bc41a06499762c20e4da0f44ceabd9269320fe75d98911da7d622c221b8b

The raw archive is preserved separately from the Git repository.
Statistical summaries and final figures are included in
docs/reports/phase-8-assets.

Do not treat failed attempts as accepted experimental data.

## 10. Experimental Automation

The six batch wrappers used during the campaign are preserved in
[qos/automation/phase8](../qos/automation/phase8/README.md).

The associated README describes the exact scenario arguments,
deployment prerequisites and execution sequence.
