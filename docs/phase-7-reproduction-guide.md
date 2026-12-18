# Phase 7 — Reproduction Guide

## 1. Prerequisites

- Operational Phase 5 and Phase 6 environments.
- Ubuntu Server 24.04 virtual machines.
- K3s, Argo CD and free5GC v4.2.2.
- UERANSIM v3.3.0.
- Operational gtp5g kernel module.
- Deployed Auto5G Edge application.
- Private UE configuration profiles.
- Helm, Python and PyYAML.

Validated QoS implementation merge commit: aa9bd8a.

## 2. Repository Validation

From the repository root:

```bash
bash 5g-core/validation/validate-baseline.sh
python3 5g-core/validation/validate-slicing.py
python3 5g-core/validation/validate-qos.py
```

All validation checks must pass before deployment.

## 3. Subscriber Provisioning

Stop active vehicle sessions before modifying
subscriber configurations.

Create and verify a MongoDB backup on VM1:

```bash
umask 077

B="$HOME/auto5g-backups/pre-v2-$(date -u +%Y%m%d-%H%M%S)"
mkdir -p "$B"

sudo kubectl exec -n free5gc mongodb-0 -- \
    mongodump --db free5gc --archive --gzip \
    > "$B/free5gc.archive.gz"

test -s "$B/free5gc.archive.gz"
gzip -t "$B/free5gc.archive.gz"
```

Provision both laboratory subscribers with:

- SST 1, SD 000001, auto5g-telemetry.
- SST 2, SD 000002, auto5g-safety.
- Corresponding session management subscriptions.
- Corresponding SMF selection subscriptions.
- Corresponding SM policy information.

Preserve existing authentication credentials.

The validated laboratory provisioning script is
versioned in the repository at:

    5g-core/subscribers/prepare-v2.js

Transfer the script from the repository to VM1:

    scp 5g-core/subscribers/prepare-v2.js projet@192.168.56.10:/home/projet/auto5g-slicing/

The target directory must exist before transfer.

The script assumes the existing V1 subscriber data.
It is not a transactional database migration.
A verified MongoDB backup is required before execution.

Execute the reviewed provisioning script:

```bash
sudo kubectl exec -n free5gc mongodb-0 -- \
    mongosh --quiet --eval \
    "$(cat "$HOME/auto5g-slicing/prepare-v2.js")"
```

Verify that both subscribers have the expected
Safety and Telemetry session profiles.

## 4. Prepare UE Profiles

Use the two-slices configuration templates under:

    ueransim/configs/

Preserve the existing private authentication
parameters from the baseline profiles.

Copy the sessions, configured-nssai and
default-nssai fields from the two-slices templates
into the corresponding private profiles.

Store the resulting files under ueransim/private/
with file permissions 600.

Never commit private UE credentials.

## 5. Deploy V2

Transfer the following manifest to VM1:

    gitops/applications/free5gc-slicing.yaml

Apply the manifest:

```bash
sudo kubectl apply -f \
    ~/auto5g-slicing/free5gc-slicing.yaml
```

Inspect the planned changes through Argo CD.

The expected configuration changes affect
AMF, SMF, NSSF and UPF.

Synchronize only after reviewing the differences.

## 6. Deploy V3

Stop all active vehicle sessions.

Transfer the V3 manifest to VM1:

    gitops/applications/free5gc-slicing-qos.yaml

Apply the manifest:

```bash
sudo kubectl apply -f \
    ~/auto5g-slicing/free5gc-slicing-qos.yaml
```

V3 uses both Helm values files:

- gitops/environments/slicing/values.yaml
- gitops/environments/slicing-qos/values.yaml

Check the OutOfSync resources:

```bash
sudo kubectl get application free5gc -n argocd -o json |
python3 -c '
import json, sys
for r in json.load(sys.stdin)["status"]["resources"]:
    if r.get("status") == "OutOfSync":
        print(r["kind"], r["name"])
'
```

Only the UPF ConfigMap and Deployment should
change when transitioning from V2 to V3.

Synchronize:

```bash
sudo kubectl patch application free5gc -n argocd \
    --type merge \
    -p '{"operation":{"sync":{"prune":false}}}'
```

Wait for synchronization and rollout:

```bash
sudo kubectl wait application/free5gc \
    -n argocd \
    --for=jsonpath='{.status.sync.status}'=Synced \
    --timeout=300s

sudo kubectl rollout status \
    deployment/free5gc-free5gc-upf-upf \
    -n free5gc --timeout=180s
```

## 7. Verify Automatic QoS Installation

```bash
sudo kubectl logs -n free5gc \
    deployment/free5gc-free5gc-upf-upf |
    grep -E '\[QoS\]|\[wrapper\]'
```

Expected confirmation:

    [QoS] V3 policy installed successfully

Inspect the installed configuration:

```bash
sudo kubectl exec -n free5gc \
    deployment/free5gc-free5gc-upf-upf -- sh -c '
tc -s class show dev eth0
tc -s qdisc show dev eth0
tc filter show dev eth0 parent 1:
iptables -t mangle -L POSTROUTING -n -v
'
```

## 8. Verify PFCP Association

```bash
sudo kubectl get pods -n free5gc -o wide |
    grep -E 'smf|upf'

sudo kubectl logs -n free5gc \
    deployment/free5gc-free5gc-smf-smf --tail=60 |
    grep -Ei 'association|PFCP|UPF'
```

If SMF retains an obsolete UPF address,
recreate the SMF pod during a maintenance window.

Wait for its rollout and verify:

    Received PFCP Association Setup Accepted Response

The accepted association must reference
the current UPF pod IP.

## 9. Start the gNB

On VM2:

```bash
cd ~/auto5g-phase7

rm -f .v3-start

UERANSIM_DIR="$HOME/auto5g-lab/UERANSIM" \
bash ueransim/scripts/start_gnb.sh two-slices
```

Wait for successful NG Setup.

## 10. Start the Vehicles

Open a separate VM2 terminal for CAR-01:

```bash
cd ~/auto5g-phase7

sudo env \
    UERANSIM_DIR="$HOME/auto5g-lab/UERANSIM" \
    PYTHON_BIN="$HOME/auto5g-phase6/.venv/bin/python" \
    EDGE_URL="http://10.43.250.218:8000" \
    START_GATE="$HOME/auto5g-phase7/.v3-start" \
    GATE_TIMEOUT=900 \
    bash ueransim/scripts/start_vehicle.sh CAR-01 two-slices
```

Repeat in another terminal for CAR-02.

Both vehicles must display READY.

Adjust local installation paths when reproducing
the environment on another machine.

## 11. Reset Edge Application State

On VM1, recreate the Edge pod before releasing
the shared vehicle start signal.

```bash
sudo kubectl delete -n auto5g-edge \
    $(sudo kubectl get pods -n auto5g-edge -o name |
    grep '^pod/auto5g-edge-') --timeout=120s

sudo kubectl rollout status deployment/auto5g-edge \
    -n auto5g-edge --timeout=120s
```

Validate the application:

```bash
curl -fsS http://10.43.250.218:8000/health
curl -fsS http://10.43.250.218:8000/events
curl -fsS http://10.43.250.218:8000/vehicles
```

The application must be healthy and both
events and vehicles lists must be empty.

## 12. Execute the Scenario

On VM2:

```bash
touch ~/auto5g-phase7/.v3-start
date -u +%FT%T.%3NZ
```

Wait approximately 35 seconds.

## 13. Collect Evidence

On VM1:

```bash
D="$HOME/auto5g-results/v3-functional"

mkdir -p "$D"

curl -fsS http://10.43.250.218:8000/events \
    > "$D/events.json"

curl -fsS http://10.43.250.218:8000/vehicles \
    > "$D/vehicles.json"

sudo kubectl exec -n free5gc \
    deployment/free5gc-free5gc-upf-upf -- sh -c '
tc -s class show dev eth0
tc -s qdisc show dev eth0
iptables -t mangle -L POSTROUTING -n -v
' > "$D/qos-counters.txt"
```

Verify that both vehicles reached their destinations,
all generated commands completed, and both QoS
classes carried traffic.

## 14. Infrastructure Stability

Inspect kernel logs on both VMs using the
actual experiment start time.

For a short test:

```bash
sudo journalctl -k --since "5 minutes ago" --no-pager |
    grep -Ei 'soft lockup|hard lockup|rcu.*stall|clocksource.*watchdog' || true
```

Reject performance measurements affected
by infrastructure timing failures.

## 15. Configuration Switching

V1 uses the baseline Helm environment.
V2 uses the slicing Helm environment.
V3 uses the slicing environment and QoS overlay.

Stop vehicle sessions before switching.

Review Argo CD differences before synchronization.

After any UPF rollout, verify PFCP association,
PDU sessions and data-plane connectivity.

Preserve MongoDB backups and private UE profiles.
