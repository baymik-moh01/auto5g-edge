# Phase 6 — Edge and Vehicle Integration Reproduction Guide

## 1. Purpose

This guide describes the procedures required to reproduce
the Phase 6 Edge and vehicle integration environment.

It covers:

- Prerequisite 5G infrastructure.
- Edge application validation.
- Initial manual Kubernetes deployment.
- Vehicle simulation environment preparation.
- Single-vehicle integration.
- Synchronized two-vehicle integration.
- Continuous integration and container publication.
- Private registry authentication.
- Argo CD deployment.
- Post-GitOps functional validation.
- Controlled shutdown and evidence collection.

The guide distinguishes historically validated procedures
from the final recommended GitOps deployment method.

## 2. Validated Revisions

The following revisions identify the tested components.

| Component | Revision |
|---|---|
| Edge implementation | 444a1cf |
| Edge implementation merge | 9bee7e9 |
| Vehicle integration PR #13 | a4d6b62 |
| Initial Edge Helm chart | 1e5cc9a |
| GHCR publication workflow | b21d0b9 |
| GHCR publication merge | 4265f58 |
| Argo CD integration | 74f8715 |
| Argo CD integration merge | be42135 |

The vehicle integration revision was tested before its
final merge into main.

The synchronized two-vehicle experiment additionally
used a locally modified vehicle launcher.

PR #13 remained open at the time this guide was prepared.

A checkout of main alone must therefore not be assumed
to contain the complete tested vehicle implementation.

## 3. Prerequisites

### 3.1 Infrastructure

Complete the infrastructure and network preparation
described in the previous phase documentation.

Relevant documents:

- phase-4-reproduction-guide.md
- phase-5-reproduction-guide.md
- architecture/phase-5-ran-integration.md
- phase-5-validation-results.md

Required infrastructure:

| Component | Requirement |
|---|---|
| VM1 | Ubuntu Server 24.04 |
| VM2 | Ubuntu Server 24.04 |
| VM1 host-only address | 192.168.56.10 |
| VM2 host-only address | 192.168.56.20 |
| Kubernetes | K3s on VM1 |
| 5G Core | free5GC v4.2.2 |
| RAN and UE | UERANSIM v3.3.0 |
| Deployment tool | Helm |
| GitOps controller | Argo CD |
| Development workstation | WSL with Git |

Docker is required for reproducing the historical local
image build.

Docker is not required on VM1 for the final GitOps
deployment because K3s uses its container runtime.

### 3.2 Network Requirements

The following baseline connectivity must be available:

- VM1 and VM2 host-only network connectivity.
- SCTP connectivity from gNB to AMF.
- N3 GTP-U connectivity from gNB to UPF.
- N4 PFCP connectivity between SMF and UPF.
- Correct UE subscriber configuration.
- Baseline S-NSSAI and DNN configuration.
- Routing between the RAN VM and the Kubernetes network.
- Previously validated N3 NAT exemption.

The baseline network parameters are:

| Parameter | Value |
|---|---|
| PLMN | 001/01 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| UE pool | 10.61.0.0/16 |
| Pod network | 10.42.0.0/16 |
| Service network | 10.43.0.0/16 |
| AMF endpoint | 192.168.56.10:31412/SCTP |

Phase 6 does not require an additional Safety slice.

### 3.3 Credential Requirements

The operator requires:

- Authorized access to the private GitHub repository.
- An existing Argo CD repository credential.
- A temporary read-only GHCR credential.
- Authorized Kubernetes administrative access.
- Valid private UE subscriber profiles.

Subscriber authentication keys and registry credentials
must not be committed to Git.

## 4. Initial Infrastructure Validation

### 4.1 VM1 — Kubernetes

```bash
sudo kubectl get nodes

sudo kubectl get pods -n free5gc

sudo kubectl get applications -n argocd

sudo kubectl get svc -n free5gc
```

Expected:

- K3s node Ready.
- All required free5GC Pods Running and Ready.
- free5gc Application Synced and Healthy.
- AMF NodePort available.

Do not continue an integration test while the node
is NotReady or required network functions are unavailable.

### 4.2 VM2 — RAN Environment

```bash
ip -br addr

ip route

ip rule show

ping -c 3 192.168.56.10

test -x "$HOME/auto5g-lab/UERANSIM/build/nr-gnb"

test -x "$HOME/auto5g-lab/UERANSIM/build/nr-ue"
```

Verify the existing route to the Kubernetes Pod network.

```bash
ip route show 10.42.0.0/24
```

The validated laboratory route uses VM1 as the next hop.

If required, consult the Phase 5 networking procedure
before modifying existing network configuration.

### 4.3 Verify the N3 NAT Exemption

On VM1:

```bash
sudo iptables -w -t nat -C POSTROUTING \
  -s 10.42.0.0/24 \
  -d 192.168.56.20/32 \
  -o enp0s8 \
  -j ACCEPT
```

This read-only check verifies the previously established
NAT exemption.

Do not introduce duplicate rules or replace the existing
network configuration unnecessarily.

## 5. Prepare the Edge Source Code

On WSL:

```bash
cd ~/projects/auto5g-edge

git fetch origin
```

The historical Edge application revision can be inspected
in a separate detached worktree.

```bash
git worktree add --detach \
  ~/projects/auto5g-edge-phase6-reference \
  444a1cf
```

For the final GitOps configuration, use the approved
repository state containing merge commit be42135.

```bash
git show --stat be42135
```

Do not reset or overwrite an existing development branch.

## 6. Validate the Edge Application Locally

This procedure requires Python 3.14 for consistency
with the validated Edge CI workflow.

On WSL, inside the Edge reference worktree:

```bash
cd ~/projects/auto5g-edge-phase6-reference

python3.14 -m venv .venv

source .venv/bin/activate

python -m pip install -r edge/requirements-dev.txt

python -m pytest -q edge/tests
```

Expected historical result:

    12 tests passed

The test count may change in subsequent revisions.

The independent integration review additionally
validated application behavior beyond these unit tests.

## 7. Historical Manual Edge Deployment

This section reproduces the original Phase 6 deployment
method used before GHCR and Argo CD integration.

It is retained for historical reproducibility.

Do not execute this installation against an Edge
Deployment already managed by Argo CD.

### 7.1 Build the Container Image

On WSL:

```bash
cd ~/projects/auto5g-edge-phase6-reference

docker build \
  -f edge/Dockerfile \
  -t auto5g-edge:review-444a1cf \
  .
```

The repository root is the Docker build context because
the image includes the baseline dashboard assets.

### 7.2 Local Container Smoke Test

```bash
docker run -d \
  --name edge-reference-test \
  -p 127.0.0.1:8000:8000 \
  auto5g-edge:review-444a1cf
```

Verify the application:

```bash
curl -fsS http://127.0.0.1:8000/health

curl -fsS http://127.0.0.1:8000/vehicles

curl -fsS http://127.0.0.1:8000/events

docker logs edge-reference-test
```

Remove the temporary container:

```bash
docker rm -f edge-reference-test
```

### 7.3 Export the Image

```bash
mkdir -p ~/projects/auto5g-transfer

docker save \
  auto5g-edge:review-444a1cf \
  -o ~/projects/auto5g-transfer/edge-444a1cf.tar

cd ~/projects/auto5g-transfer

sha256sum edge-444a1cf.tar \
  > edge-444a1cf.tar.sha256
```

Transfer both files to VM1:

```bash
scp edge-444a1cf.tar \
    edge-444a1cf.tar.sha256 \
    projet@192.168.56.10:/home/projet/auto5g-phase6/
```

### 7.4 Import the Image into K3s

On VM1:

```bash
cd ~/auto5g-phase6

sha256sum -c edge-444a1cf.tar.sha256

sudo k3s ctr images import edge-444a1cf.tar

sudo k3s ctr images list | grep auto5g-edge
```

The newly generated archive checksum must match its
corresponding checksum file.

A rebuilt image archive is not guaranteed to have
the same checksum as the historical archive.

### 7.5 Prepare the Historical Helm Chart

On WSL:

```bash
cd ~/projects/auto5g-edge

git archive \
  --format=tar \
  --output=/tmp/edge-helm-1e5cc9a.tar \
  1e5cc9a edge/helm
```

Transfer the archive to VM1:

```bash
scp /tmp/edge-helm-1e5cc9a.tar \
  projet@192.168.56.10:/home/projet/auto5g-phase6/
```

On VM1:

```bash
cd ~/auto5g-phase6

mkdir -p historical-chart

tar -xf edge-helm-1e5cc9a.tar \
  -C historical-chart
```

### 7.6 Install the Historical Helm Release

This step is intended only for a fresh historical
deployment without an existing Edge Argo CD Application.

Check the current management state first:

```bash
sudo kubectl get application auto5g-edge \
  -n argocd --ignore-not-found
```

If the Edge Application exists, stop this procedure
and use the GitOps deployment section instead.

For the historical manual installation:

```bash
sudo helm upgrade --install auto5g-edge \
  ~/auto5g-phase6/historical-chart/edge/helm \
  --namespace auto5g-edge \
  --create-namespace \
  --kubeconfig /etc/rancher/k3s/k3s.yaml \
  --wait \
  --timeout 120s
```

The historical chart uses:

    image: auto5g-edge:review-444a1cf
    imagePullPolicy: Never

### 7.7 Validate the Edge Service

```bash
sudo kubectl get pods -n auto5g-edge

sudo kubectl get svc auto5g-edge \
  -n auto5g-edge

sudo kubectl get endpointslice \
  -n auto5g-edge
```

Retrieve the assigned Service IP dynamically:

```bash
EDGE_IP=$(sudo kubectl get svc auto5g-edge \
  -n auto5g-edge \
  -o jsonpath='{.spec.clusterIP}')

echo "$EDGE_IP"

curl -fsS "http://$EDGE_IP:8000/health"
```

The historical laboratory assigned:

    10.43.250.218

A fresh Kubernetes cluster may assign a different
Service address.

Use the actual allocated address in vehicle configuration.

## 8. Prepare the Vehicle Integration Code

The validated vehicle integration is identified by
PR #13 revision a4d6b62.

Until this contribution is merged, retrieve it explicitly.

On WSL:

```bash
cd ~/projects/auto5g-edge

git fetch origin refs/pull/13/head

git cat-file -e a4d6b62^{commit}
```

Create a separate reference worktree:

```bash
git worktree add --detach \
  ~/projects/auto5g-vehicles-reference \
  a4d6b62
```

This avoids mixing pending vehicle changes with the
approved main branch.

The historical combined integration was performed in
a dedicated local integration worktree.

## 9. Prepare the VM2 Vehicle Runtime

### 9.1 Transfer the Vehicle Source

On WSL:

```bash
cd ~/projects/auto5g-vehicles-reference

git archive \
  --format=tar.gz \
  --output=/tmp/phase6-vehicles-a4d6b62.tar.gz \
  HEAD contracts vehicles ueransim

cd /tmp

sha256sum phase6-vehicles-a4d6b62.tar.gz \
  > phase6-vehicles-a4d6b62.tar.gz.sha256

scp phase6-vehicles-a4d6b62.tar.gz \
    phase6-vehicles-a4d6b62.tar.gz.sha256 \
    projet@192.168.56.20:/home/projet/
```

### 9.2 Extract the Source

For a new reproduction environment on VM2:

```bash
cd ~

sha256sum -c phase6-vehicles-a4d6b62.tar.gz.sha256

mkdir -p ~/auto5g-phase6-reproduction

tar -xzf phase6-vehicles-a4d6b62.tar.gz \
  -C ~/auto5g-phase6-reproduction
```

The validated operational environment used:

    ~/auto5g-phase6

The following sections use that existing laboratory
directory.

For a fresh reproduction, substitute the new directory
consistently.

Do not overwrite an existing private subscriber profile
or previously collected evidence.

### 9.3 Python Environment

The vehicle runtime was validated using Python 3.12.

Install virtual environment support if missing:

```bash
sudo apt-get install python3.12-venv
```

Use the dependency files and installation instructions
provided by the selected vehicle revision.

Create the environment:

```bash
cd ~/auto5g-phase6

python3.12 -m venv .venv

source .venv/bin/activate
```

Inspect the available dependency definitions:

```bash
find vehicles ueransim \
  -type f -name '*requirements*.txt'
```

Install the requirements specified by the vehicle
contribution.

Validate the resulting environment:

```bash
python -m pip check
```

The validated integration environment successfully
executed 72 tests.

The repository validation script can be used where
its required test dependencies are installed:

```bash
bash ueransim/tests/validate.sh
```

### 9.4 Private UE Profiles

Prepare private profiles using the existing subscriber
configuration validated during Phase 5.

Expected profile locations:

    ueransim/private/ue-car01-baseline.yaml
    ueransim/private/ue-car02-baseline.yaml

Use separate subscriber identities for each vehicle.

Both profiles must match the configured free5GC
subscriber authentication parameters.

Baseline profile requirements:

| Parameter | Value |
|---|---|
| MCC | 001 |
| MNC | 01 |
| DNN | auto5g-telemetry |
| SST | 1 |
| SD | 000001 |
| Session count | 1 per UE |
| CAR-01 TUN prefix | car01tun |
| CAR-02 TUN prefix | car02tun |

The tested configuration uses a /32 UE TUN netmask.

Restrict private profile access:

```bash
chmod 700 ueransim/private

chmod 600 ueransim/private/ue-car01-baseline.yaml

chmod 600 ueransim/private/ue-car02-baseline.yaml
```

Verify that these files are excluded from Git.

Do not reproduce subscriber keys in this guide.

## 10. Start the Baseline gNB

On VM2, before starting a new gNB instance:

```bash
pgrep -af 'nr-gnb|nr-ue' || true
```

If a valid baseline gNB is already running, reuse it.

Otherwise, in a dedicated terminal:

```bash
cd ~/auto5g-phase6

mkdir -p evidence/reproduction

sudo env \
  UERANSIM_DIR="$HOME/auto5g-lab/UERANSIM" \
  bash ueransim/scripts/start_gnb.sh baseline \
  2>&1 | tee evidence/reproduction/gnb.log
```

Expected:

    SCTP connection established
    NG Setup procedure is successful

Keep the gNB terminal active.

Do not launch duplicate gNB processes.

## 11. Single-Vehicle Integration

### 11.1 Preconditions

Verify Edge health on VM1:

```bash
curl -fsS http://10.43.250.218:8000/health
```

Verify that no previous CAR-01 process or routing
configuration remains on VM2:

```bash
pgrep -af 'nr-ue|start_vehicle|vehicles.src.agent' || true

ip -br addr

ip rule show

ip route show table 2001 2>/dev/null || true
```

The Edge endpoint shown here is the validated
laboratory address.

Substitute the actual Service IP if necessary.

### 11.2 Launch CAR-01

On VM2:

```bash
cd ~/auto5g-phase6

mkdir -p evidence/reproduction

sudo env \
  UERANSIM_DIR="$HOME/auto5g-lab/UERANSIM" \
  PYTHON_BIN="$HOME/auto5g-phase6/.venv/bin/python" \
  UE_CONFIG="$HOME/auto5g-phase6/ueransim/private/ue-car01-baseline.yaml" \
  EDGE_URL=http://10.43.250.218:8000 \
  SESSION_TIMEOUT=90 \
  bash ueransim/scripts/start_vehicle.sh CAR-01 baseline \
  > evidence/reproduction/car01.log 2>&1
```

Keep this terminal active.

Monitor the experiment from a separate terminal:

```bash
cd ~/auto5g-phase6

tail -f evidence/reproduction/car01.log
```

Expected behavior:

- UE registration.
- PDU session establishment.
- TUN interface creation.
- Policy routing configuration.
- Source-bound Edge health validation.
- Python agent execution.
- Telemetry and safety position transmission.

### 11.3 Validate the Vehicle Routing

On VM2:

```bash
ip -br addr | grep car01tun

ip rule show

ip route show table 2001
```

Retrieve the assigned UE address:

```bash
UE_IP=$(ip -4 -o addr show dev car01tun0 \
  | awk '{print $4}' | cut -d/ -f1)

echo "$UE_IP"
```

Verify the selected network path:

```bash
ip route get 10.43.250.218 from "$UE_IP"

curl --interface "$UE_IP" \
  --max-time 5 \
  -fsS http://10.43.250.218:8000/health
```

The assigned UE IP is dynamic.

Do not assume that the address will always match the
historical value 10.61.0.10.

### 11.4 Verify Edge Reception

On VM1:

```bash
curl -fsS http://10.43.250.218:8000/vehicles \
  | python3 -m json.tool

sudo kubectl logs deployment/auto5g-edge \
  -n auto5g-edge --tail=30
```

Expected:

- CAR-01 appears in the vehicle state.
- Telemetry updates are active.
- Safety position updates are active.
- Both POST endpoints return HTTP 200.
- Command polling returns HTTP 200.

CAR-01 eventually stops at the simulation boundary.

A single active vehicle is not expected to generate
the two-vehicle collision avoidance scenario.

## 12. Synchronized Two-Vehicle Experiment

### 12.1 Purpose

This experiment validates collision avoidance between
two simultaneously operating simulated vehicles.

A startup barrier is required to coordinate vehicle
agent execution after independent PDU session setup.

The historical successful test used a locally modified
launcher.

This modification was not yet merged into PR #13
when the guide was prepared.

### 12.2 Prepare the Local Synchronization Variant

On VM2:

```bash
cd ~/auto5g-phase6

python3 - <<'PY'
from pathlib import Path

source = Path("ueransim/scripts/start_vehicle.sh")
target = Path("ueransim/scripts/start_vehicle_sync.sh")

content = source.read_text()

marker = "# Demarrer l'agent."

assert content.count(marker) == 1, (
    "Expected launcher marker not found; "
    "review the selected revision"
)

gate = '''# Optional synchronization barrier.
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

'''

target.write_text(content.replace(marker, gate + marker))
print("Local synchronization variant created")
PY

bash -n ueransim/scripts/start_vehicle_sync.sh
```

This procedure preserves the original launcher.

Once the official launcher supports synchronization,
use the reviewed official implementation instead.

### 12.3 Prepare a Fresh Experiment

Stop any active vehicle launchers using the controlled
shutdown procedure before starting the experiment.

Save any previous Edge vehicle state and event history.

For the historical manual deployment, the Edge state
was reset before the successful two-vehicle experiment.

If a fresh Edge state is required for reproduction,
a controlled Pod replacement can be performed after
saving evidence and stopping all vehicles.

This intentionally interrupts the single-replica
Edge application and clears its in-memory state.

Verify that the vehicle list and event list are empty
before starting the collision experiment.

On VM2:

```bash
cd ~/auto5g-phase6

RUN="$HOME/auto5g-phase6/evidence/dual-reproduction-$(date -u +%Y%m%dT%H%M%SZ)"

mkdir -p "$RUN"

echo "$RUN"
```

Use the same RUN directory in every experiment terminal.

Ensure that its start.signal file does not exist.

### 12.4 Launch CAR-02

The successful historical recovery started CAR-02 first.

In a dedicated VM2 terminal:

```bash
cd ~/auto5g-phase6

# Set RUN to the experiment directory created above.
test -d "$RUN"
test ! -e "$RUN/start.signal"

sudo env \
  UERANSIM_DIR="$HOME/auto5g-lab/UERANSIM" \
  PYTHON_BIN="$HOME/auto5g-phase6/.venv/bin/python" \
  UE_CONFIG="$HOME/auto5g-phase6/ueransim/private/ue-car02-baseline.yaml" \
  EDGE_URL=http://10.43.250.218:8000 \
  SESSION_TIMEOUT=90 \
  START_GATE="$RUN/start.signal" \
  GATE_TIMEOUT=180 \
  bash ueransim/scripts/start_vehicle_sync.sh CAR-02 baseline \
  > "$RUN/car02.log" 2>&1
```

The agent remains blocked until the shared signal
is released.

### 12.5 Launch CAR-01

Approximately 15 seconds after launching CAR-02,
start CAR-01 in another VM2 terminal.

Set RUN to the same experiment directory.

```bash
cd ~/auto5g-phase6

test -d "$RUN"
test ! -e "$RUN/start.signal"

sudo env \
  UERANSIM_DIR="$HOME/auto5g-lab/UERANSIM" \
  PYTHON_BIN="$HOME/auto5g-phase6/.venv/bin/python" \
  UE_CONFIG="$HOME/auto5g-phase6/ueransim/private/ue-car01-baseline.yaml" \
  EDGE_URL=http://10.43.250.218:8000 \
  SESSION_TIMEOUT=90 \
  START_GATE="$RUN/start.signal" \
  GATE_TIMEOUT=180 \
  bash ueransim/scripts/start_vehicle_sync.sh CAR-01 baseline \
  > "$RUN/car01.log" 2>&1
```

The startup order is part of the observed successful
procedure, not a proven solution to every radio failure.

### 12.6 Release the Shared Startup Barrier

In a separate VM2 controller terminal, configure RUN
to the same experiment directory.

Execute only while both vehicle launchers are active.

```bash
(
set -euo pipefail

test -d "$RUN"
test ! -e "$RUN/start.signal"

DEADLINE=$((SECONDS + 120))

until grep -q "CAR-01 READY" "$RUN/car01.log" \
   && grep -q "CAR-02 READY" "$RUN/car02.log"
do
    if (( SECONDS >= DEADLINE )); then
        echo "FAIL: vehicles did not become ready"
        exit 1
    fi

    sleep 1
done

IP1=$(ip -4 -o addr show dev car01tun0 \
  | awk '{print $4}' | cut -d/ -f1)

IP2=$(ip -4 -o addr show dev car02tun0 \
  | awk '{print $4}' | cut -d/ -f1)

test -n "$IP1"
test -n "$IP2"
test "$IP1" != "$IP2"

curl --interface "$IP1" --max-time 5 \
  -fsS http://10.43.250.218:8000/health

curl --interface "$IP2" --max-time 5 \
  -fsS http://10.43.250.218:8000/health

pgrep -f '^bash ueransim/scripts/start_vehicle_sync.sh CAR-01 baseline$' \
  >/dev/null

pgrep -f '^bash ueransim/scripts/start_vehicle_sync.sh CAR-02 baseline$' \
  >/dev/null

touch "$RUN/start.signal"

date -u +%FT%T.%3NZ

echo "PASS: synchronized startup released"
)
```

Do not release the barrier if one vehicle has timed out
or its PDU session is unavailable.

### 12.7 Monitor the Collision Scenario

On VM1:

```bash
cd ~/auto5g-phase6

mkdir -p evidence/dual-reproduction

for i in $(seq 1 30); do
    date -u +%FT%TZ

    curl -fsS --max-time 5 \
      http://10.43.250.218:8000/vehicles || break

    echo
    sleep 1
done | tee evidence/dual-reproduction/snapshots.log
```

Retrieve the event history:

```bash
curl -fsS http://10.43.250.218:8000/events \
  | python3 -m json.tool
```

The historical successful scenario produced:

1. Collision risk detected.
2. SLOW_DOWN command created.
3. SLOW_DOWN command received.
4. SLOW_DOWN command completed.
5. RESUME command created.
6. RESUME command received.
7. RESUME command completed.

The exact timestamps and counters may vary.

The scenario is successful when the intended risk,
command and acknowledgement lifecycle is demonstrated.

## 13. Controlled Vehicle Shutdown

Stop log monitoring separately from vehicle execution.

Use SIGTERM to target the intended launcher.

For a single-vehicle experiment:

```bash
sudo pkill -TERM -f \
  '^bash ueransim/scripts/start_vehicle.sh CAR-01 baseline'
```

For the historical synchronized experiment:

```bash
sudo pkill -TERM -f \
  '^bash ueransim/scripts/start_vehicle_sync.sh CAR-01 baseline'

sudo pkill -TERM -f \
  '^bash ueransim/scripts/start_vehicle_sync.sh CAR-02 baseline'
```

Allow the launchers to complete their cleanup.

Verify:

```bash
pgrep -af 'nr-gnb|nr-ue|start_vehicle|vehicles.src.agent' \
  || true

ip -br addr | grep -E 'car0[12]tun|uesimtun' || true

ip rule show

for table in 2001 2002 2003 2004; do
    ip route show table "$table" 2>/dev/null || true
done

sudo find /run/auto5g \
  -name '*routing.json' -print
```

Expected:

- No active vehicle agent.
- No active vehicle UE process.
- No residual vehicle TUN interface.
- No residual vehicle routing rules.
- No residual vehicle routes.
- No remaining vehicle routing journal.

The gNB may remain active for later experiments.

If residual vehicle configuration is detected, consult:

    integration/phase-6-recovery-and-incidents.md

The dedicated routing cleanup operation can be used
after confirming that the corresponding vehicle is stopped.

## 14. Continuous Integration and GHCR Publication

The final deployment uses the workflow:

    .github/workflows/edge-ci.yaml

The workflow validates pull requests without publishing
their container images.

Successful main branch pushes affecting the configured
Edge-related paths can publish a new image to GHCR.

### 14.1 CI Verification

Review the GitHub Actions execution.

Expected steps:

- Checkout.
- Python setup.
- Dependency installation.
- Edge tests.
- Docker build.
- Container smoke test.
- Container cleanup.
- GHCR authentication on main.
- Validated image publication on main.

A successful documentation-only commit does not
necessarily trigger Edge image publication.

### 14.2 Published Image Identification

The first complete publication used:

    ghcr.io/baymik-moh01/auto5g-edge:4265f58bb0839a1b53067c8d53f48b14eb98b472

Validated image digest:

    sha256:e126d4b6160a84c5fe1ac223b14c9c12ad5f0defc1f9dd5864fd4e41ba7701d9

The historical CI pipeline completed in 47 seconds.

Use the actual publication output to identify newly
published image versions.

Do not substitute the latest Git commit for the image
tag unless that commit produced the intended image.

## 15. Configure Private Registry Authentication

### 15.1 Create the Read-Only Credential

Create a classic GitHub personal access token with:

- read:packages permission.
- A limited expiration period.
- No unnecessary repository or publication permissions.

Keep the GHCR package private.

Do not save the token in the source repository.

### 15.2 Create the Kubernetes Namespace

On VM1:

```bash
sudo kubectl create namespace auto5g-edge \
  --dry-run=client -o yaml \
  | sudo kubectl apply -f -
```

The namespace already exists in the validated laboratory.

### 15.3 Create the Registry Secret

Run the following in a private VM1 terminal without
shell tracing enabled.

```bash
(
set -euo pipefail

sudo -v

read -rsp "Enter GHCR read-only token: " GHCR_TOKEN
echo

export GHCR_TOKEN

python3 - <<'PY' | sudo kubectl apply -f -
import os
import json
import base64

username = "baymik-moh01"
token = os.environ["GHCR_TOKEN"]

assert token, "Empty registry token"

auth = base64.b64encode(
    f"{username}:{token}".encode()
).decode()

config = {
    "auths": {
        "ghcr.io": {
            "auth": auth
        }
    }
}

secret = {
    "apiVersion": "v1",
    "kind": "Secret",
    "metadata": {
        "name": "ghcr-pull-secret",
        "namespace": "auto5g-edge"
    },
    "type": "kubernetes.io/dockerconfigjson",
    "data": {
        ".dockerconfigjson": base64.b64encode(
            json.dumps(config).encode()
        ).decode()
    }
}

print(json.dumps(secret))
PY

unset GHCR_TOKEN

sudo kubectl get secret ghcr-pull-secret \
  -n auto5g-edge
)
```

Do not display the Secret data.

Only its name and type are required for validation.

## 16. Validate the Published Image

Before migrating an operational Edge deployment, verify
private image retrieval using a temporary isolated Pod.

On VM1:

```bash
sudo kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Pod
metadata:
  name: edge-registry-test
  namespace: auto5g-edge
spec:
  restartPolicy: Never
  automountServiceAccountToken: false

  imagePullSecrets:
    - name: ghcr-pull-secret

  securityContext:
    runAsNonRoot: true
    runAsUser: 65534
    runAsGroup: 65534
    seccompProfile:
      type: RuntimeDefault

  containers:
    - name: edge
      image: ghcr.io/baymik-moh01/auto5g-edge:4265f58bb0839a1b53067c8d53f48b14eb98b472
      imagePullPolicy: Always

      securityContext:
        allowPrivilegeEscalation: false
        capabilities:
          drop: ["ALL"]

      readinessProbe:
        httpGet:
          path: /health
          port: 8000
        periodSeconds: 2

      resources:
        requests:
          cpu: 100m
          memory: 128Mi
        limits:
          cpu: 500m
          memory: 256Mi
YAML

sudo kubectl wait \
  --for=condition=Ready \
  pod/edge-registry-test \
  -n auto5g-edge \
  --timeout=120s
```

Inspect the running image:

```bash
sudo kubectl get pod edge-registry-test \
  -n auto5g-edge \
  -o jsonpath='{.status.containerStatuses[0].imageID}'

echo

sudo kubectl logs edge-registry-test \
  -n auto5g-edge

sudo kubectl describe pod edge-registry-test \
  -n auto5g-edge
```

Expected:

- Private image successfully retrieved.
- Pod Running and Ready.
- Application startup successful.
- Health endpoint HTTP 200.
- Image digest matches the expected publication.

Save the validation evidence.

Remove the temporary Pod:

```bash
sudo kubectl delete pod edge-registry-test \
  -n auto5g-edge
```

Retain the registry Secret for the final deployment.

## 17. Validate the GitOps Helm Configuration

The final approved configuration is available from
merge commit be42135.

On WSL:

```bash
cd ~/projects/auto5g-edge

git show be42135:gitops/environments/baseline/edge-values.yaml

git show be42135:gitops/applications/auto5g-edge-baseline.yaml
```

The baseline environment values configure:

```yaml
replicaCount: 1

image:
  repository: ghcr.io/baymik-moh01/auto5g-edge
  tag: "4265f58bb0839a1b53067c8d53f48b14eb98b472"
  digest: "sha256:e126d4b6160a84c5fe1ac223b14c9c12ad5f0defc1f9dd5864fd4e41ba7701d9"
  pullPolicy: IfNotPresent

imagePullSecrets:
  - name: ghcr-pull-secret
```

The chart renders the digest-based image reference
when image.digest is configured.

Validate the final approved chart in a worktree
containing the corresponding configuration:

```bash
helm lint edge/helm \
  -f gitops/environments/baseline/edge-values.yaml

helm template auto5g-edge edge/helm \
  --namespace auto5g-edge \
  -f gitops/environments/baseline/edge-values.yaml
```

Confirm:

- Correct image repository.
- Correct immutable digest.
- Registry Secret reference.
- Existing Deployment and Service names.
- Existing Service selector.
- Single replica.
- Recreate strategy.
- Health probes.
- Container security restrictions.

## 18. Register the Edge Argo CD Application

### 18.1 Existing Deployment Migration

If migrating an existing manual Helm deployment,
save its current resource identity.

On VM1:

```bash
cd ~/auto5g-phase6

mkdir -p evidence/gitops

sudo kubectl get deployment auto5g-edge \
  -n auto5g-edge -o yaml \
  > evidence/gitops/deployment-before-argocd.yaml

sudo kubectl get svc auto5g-edge \
  -n auto5g-edge -o yaml \
  > evidence/gitops/service-before-argocd.yaml

sudo kubectl get svc auto5g-edge \
  -n auto5g-edge \
  -o jsonpath='{.metadata.uid}{"\n"}{.spec.clusterIP}{"\n"}'
```

Do not uninstall the historical Helm release.

For a fresh deployment without existing resources,
this migration-specific evidence is not applicable.

### 18.2 Transfer the Application Manifest

On WSL, use the approved configuration:

```bash
cd ~/projects/auto5g-edge

git show be42135:gitops/applications/auto5g-edge-baseline.yaml \
  > /tmp/auto5g-edge-baseline.yaml

scp /tmp/auto5g-edge-baseline.yaml \
  projet@192.168.56.10:/home/projet/auto5g-phase6/
```

The Application tracks main.

Review the current main configuration if it has
advanced beyond the historical validated revision.

### 18.3 Register the Application

On VM1:

```bash
cd ~/auto5g-phase6

sudo kubectl apply --dry-run=server \
  -f auto5g-edge-baseline.yaml

sudo kubectl apply \
  -f auto5g-edge-baseline.yaml

sudo kubectl get applications -n argocd
```

Argo CD retrieves the Helm chart and baseline values
from the private GitHub repository.

The existing repository credential is reused.

Manual synchronization is intentionally configured.

### 18.4 Verify Reconciliation

```bash
sudo kubectl describe application auto5g-edge \
  -n argocd
```

Confirm:

- No repository authentication error.
- No manifest generation error.
- Correct destination namespace.
- Correct target revision.
- Expected Deployment and Service resources.

During migration, OutOfSync is expected before
applying the desired configuration.

## 19. Synchronize through Argo CD

Open the existing Argo CD dashboard.

Select the auto5g-edge Application.

Inspect the desired and live resource differences.

For migration from the original deployment, the
expected changes include:

- Local image replaced by GHCR digest reference.
- Image pull policy changed to IfNotPresent.
- Registry Secret reference added.
- Argo CD resource tracking metadata added.

The Service selector, port, type and allocated
ClusterIP must be preserved.

Perform manual synchronization with:

| Option | Setting |
|---|---|
| Revision | Approved main |
| Prune | Disabled |
| Force | Disabled |
| Replace | Disabled |
| Server-Side Apply | Disabled for historical procedure |
| Dry Run | Disabled for actual synchronization |
| Auto-create namespace | Enabled |
| Deployment | Selected |
| Service | Selected |

Synchronize only the Edge Application.

Do not synchronize free5GC unnecessarily.

The existing single-replica Edge Pod is replaced
during migration.

A temporary application interruption is expected.

## 20. Validate the Final GitOps Deployment

On VM1:

```bash
sudo kubectl get applications -n argocd

sudo kubectl rollout status \
  deployment/auto5g-edge \
  -n auto5g-edge --timeout=180s

sudo kubectl get pods -n auto5g-edge -o wide

sudo kubectl get pods -n free5gc
```

Verify the desired image:

```bash
sudo kubectl get deployment auto5g-edge \
  -n auto5g-edge \
  -o jsonpath='{.spec.template.spec.containers[0].image}'

echo
```

Verify the running image:

```bash
sudo kubectl get pods -n auto5g-edge \
  -l app=auto5g-edge \
  -o jsonpath='{range .items[*]}{.status.containerStatuses[0].imageID}{"\n"}{end}'
```

Both values must correspond to the validated digest.

Verify the Service:

```bash
sudo kubectl get svc auto5g-edge \
  -n auto5g-edge \
  -o jsonpath='{.metadata.uid}{"\n"}{.spec.clusterIP}{"\n"}'
```

For the historical migration, the preserved values were:

    UID: d49e9012-b3e6-4e44-b832-6e19a7be55c7
    ClusterIP: 10.43.250.218

For another cluster, compare against that cluster's
pre-migration resource identity.

Verify the health endpoint:

```bash
EDGE_IP=$(sudo kubectl get svc auto5g-edge \
  -n auto5g-edge \
  -o jsonpath='{.spec.clusterIP}')

curl -fsS "http://$EDGE_IP:8000/health"
```

Verify Argo CD resource tracking:

```bash
sudo kubectl get deployment auto5g-edge \
  -n auto5g-edge \
  -o jsonpath='{.metadata.annotations.argocd\.argoproj\.io/tracking-id}'

echo
```

Expected historical tracking annotation:

    auto5g-edge:apps/Deployment:auto5g-edge/auto5g-edge

Both Applications should be Synced and Healthy.

The historical Helm release record remains present.

Do not use independent Helm upgrade or uninstall
operations against Argo CD-managed Edge resources.

## 21. Post-GitOps Functional Smoke Test

### 21.1 Verify Initial State

For the first historical GitOps deployment:

```bash
curl -fsS http://10.43.250.218:8000/vehicles

curl -fsS http://10.43.250.218:8000/events
```

The initial vehicle and event lists were empty.

An existing application may retain state from earlier
experiments until the Pod is replaced.

### 21.2 Execute Single-Vehicle Validation

Repeat the single-vehicle procedure from Section 11.

The smoke test must verify:

- UE registration and PDU establishment.
- Source-bound Edge connectivity.
- Telemetry reception.
- Safety position reception.
- Command polling.
- Edge application health.
- Argo CD Application health.

A short successful run is sufficient to validate basic
connectivity after the GitOps migration.

The historical experiment continued for approximately
225 seconds at the final recorded checkpoint.

Historical results:

| Metric | Result |
|---|---|
| Telemetry successful | 451 |
| Safety successful | 451 |
| Total successful | 902 |
| Recorded errors | 0 |
| CAR-01 source IP | 10.61.0.10 |
| Edge Service IP | 10.43.250.218 |

These are observed historical results, not mandatory
identical counters for every reproduction.

### 21.3 Stop and Verify Cleanup

Use the controlled shutdown procedure from Section 13.

Verify that no residual UE processes, TUN interfaces,
policy routes or routing journals remain.

## 22. Evidence Collection

### 22.1 VM1 — Deployment Evidence

```bash
cd ~/auto5g-phase6

mkdir -p evidence/gitops

sudo kubectl get applications -n argocd \
  > evidence/gitops/argocd-final-status.txt

sudo kubectl get application auto5g-edge \
  -n argocd -o yaml \
  > evidence/gitops/argocd-edge-final.yaml

sudo kubectl get deployment auto5g-edge \
  -n auto5g-edge -o yaml \
  > evidence/gitops/deployment-after-argocd.yaml

sudo kubectl get svc auto5g-edge \
  -n auto5g-edge -o yaml \
  > evidence/gitops/service-after-argocd.yaml

sudo kubectl get pods -n auto5g-edge -o wide \
  > evidence/gitops/edge-final-status.txt

sudo kubectl get pods -n free5gc \
  > evidence/gitops/free5gc-final-status.txt
```

### 22.2 VM1 — Application Evidence

Collect application state while the vehicle is still
transmitting.

```bash
cd ~/auto5g-phase6

mkdir -p evidence/gitops-smoke

curl -fsS http://10.43.250.218:8000/vehicles \
  > evidence/gitops-smoke/vehicles-active.json

curl -fsS http://10.43.250.218:8000/events \
  > evidence/gitops-smoke/events.json

sudo kubectl logs deployment/auto5g-edge \
  -n auto5g-edge --since=10m \
  > evidence/gitops-smoke/edge.log

sudo kubectl get applications -n argocd \
  > evidence/gitops-smoke/argocd-status.txt
```

For another experiment, use a new evidence directory
to avoid overwriting historical records.

### 22.3 VM2 — Vehicle Evidence

Preserve:

- gNB startup logs.
- UE registration and PDU session logs.
- Vehicle source address and routing information.
- Vehicle agent request counters.
- Synchronization barrier timestamps when applicable.
- Controlled shutdown logs.
- Final routing cleanup verification.

### 22.4 Evidence Security

Review all evidence before sharing or committing.

Do not publish:

- Subscriber authentication keys.
- Private UE profiles.
- Registry tokens.
- Kubernetes Secret contents.
- SSH private keys.
- Unsanitized sensitive packet captures.

## 23. Deploying a Future Edge Version

The final architecture separates image publication
from deployment version selection.

For a future application update:

1. Modify the Edge application source.
2. Create a pull request.
3. Validate the Edge CI workflow.
4. Merge approved changes into main.
5. Verify successful image publication.
6. Identify the new image digest.
7. Update the environment-specific Helm values.
8. Review and merge the configuration change.
9. Review the Argo CD desired/live differences.
10. Perform a controlled synchronization.
11. Verify the running digest and application health.
12. Perform a functional regression test.

The CI workflow does not automatically modify the
pinned image digest.

The desired deployment configuration remains under
explicit Git-based version control.

## 24. Reproduction Limitations

Successful reproduction depends on the availability
of the tested source revisions, container image and
compatible laboratory infrastructure.

The following factors may vary:

- UE registration duration.
- PDU session establishment duration.
- Dynamic UE addresses.
- Kubernetes Pod addresses.
- Service allocation on fresh clusters.
- Image retrieval duration.
- Application startup duration.
- Virtual machine scheduling behavior.

The available evidence validates functional behavior
but does not establish deterministic performance.

The guide does not introduce new network slices
or QoS enforcement.

The synchronized vehicle launcher remains a local
reference until the official PR #13 correction
is reviewed and merged.

## 25. Final Acceptance Checklist

| Verification | Expected result |
|---|---|
| K3s node | Ready |
| free5GC Pods | All required Pods Ready |
| free5gc Application | Synced / Healthy |
| Edge Application | Synced / Healthy |
| Edge container | Running / Ready |
| Registry authentication | Successful |
| Running image | Expected immutable digest |
| Edge health | HTTP 200 |
| Existing Service identity | Preserved during migration |
| gNB NG Setup | Successful |
| UE registration | Successful |
| PDU session | Established |
| Source-bound Edge connectivity | Successful |
| Telemetry stream | Active |
| Safety position stream | Active |
| Collision scenario | Validated in two-vehicle test |
| Command lifecycle | Received and completed |
| Controlled shutdown | Successful |
| Routing cleanup | No residual vehicle configuration |
| Evidence | Saved and reviewed |

The Phase 6 baseline is suitable for subsequent
network slicing integration after the remaining
repository contributions are finalized.
