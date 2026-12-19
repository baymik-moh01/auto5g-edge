# Phase 8 — Experimental Batch Automation

These scripts preserve the automation used during the
19 December 2026 experimental campaign.

## Available Scripts

| Core VM | RAN VM | Purpose |
|---|---|---|
| batch-core.sh | batch-ran.sh | Main two-UE QoS experiments |
| batch-core-one.sh | batch-ran-one.sh | Additional single-UE experiments |
| batch-core-tcp.sh | batch-ran-tcp.sh | Dedicated TCP throughput experiments |

## Prerequisites

- Core VM: ~/auto5g-phase8 with the QoS measurement tools.
- RAN VM: ~/auto5g-phase8 with measurement tools.
- Vehicle scripts and private UE profiles under ~/auto5g-phase7.
- UERANSIM binaries and Python environment available on VM2.
- Synchronized clocks.
- Lab SSH connectivity between VM2 and VM1.
- Correct GitOps configuration deployed before each batch.

Copy the appropriate wrappers to ~/auto5g-phase8 on each VM.

The scripts preserve the original experimental paths, IP addresses
and Git revision. Adapt these values when reproducing the campaign
on a different infrastructure.

## SSH Multiplexing

On VM2:

    ssh -M -S "$HOME/.ssh/auto5g-phase8.sock" \
        -o ControlPersist=30m \
        -fN projet@192.168.56.10

## Execution

Start the correct gNB mode on VM2.

Always launch the Core wrapper first, followed by the matching
RAN wrapper using identical scenario arguments.

### V1 Main Experiments

    bash batch-core.sh SL0:1 SL0:2 SL0:3 SL1:1 SL1:2 SL1:3
    bash batch-ran.sh SL0:1 SL0:2 SL0:3 SL1:1 SL1:2 SL1:3

### V2 Main Experiments

    bash batch-core.sh SL2-NL:1 SL2-NL:2 SL2-NL:3 SL2:1 SL2:2 SL2:3
    bash batch-ran.sh SL2-NL:1 SL2-NL:2 SL2-NL:3 SL2:1 SL2:2 SL2:3

### V3 Main Experiments

    bash batch-core.sh SL3-NL:1 SL3-NL:2 SL3-NL:3 SL3:1 SL3:2 SL3:3
    bash batch-ran.sh SL3-NL:1 SL3-NL:2 SL3-NL:3 SL3:1 SL3:2 SL3:3

### V1 Single-UE Experiments

    bash batch-core-one.sh SL0:1 SL0:2 SL0:3
    bash batch-ran-one.sh SL0:1 SL0:2 SL0:3

### Dedicated TCP Experiments

Use the TCP wrappers with the scenario corresponding to the
currently deployed configuration.

| Configuration | Scenario |
|---|---|
| V1 | SL0 |
| V2 | SL2-NL |
| V3 | SL3-NL |

Example for V3:

    bash batch-core-tcp.sh SL3-NL:1 SL3-NL:2 SL3-NL:3
    bash batch-ran-tcp.sh SL3-NL:1 SL3-NL:2 SL3-NL:3

## Output

Main results: qos/results/

TCP results: qos/tcp-results/

The wrappers are infrastructure-specific snapshots of the validated
experimental procedure, not a general-purpose deployment framework.

Never overwrite accepted experiment directories. Preserve failed
attempts separately before retrying a condition.
