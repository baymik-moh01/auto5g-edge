# Auto5G Edge — Phase 4 Reproduction Guide

## 1. Objective

Reproduce the free5GC Baseline V1 deployment
on a single-node K3s cluster using Argo CD.

This guide covers:

- Infrastructure prerequisites.
- Argo CD installation.
- Administrative access.
- GitHub repository authentication.
- GitOps Application creation.
- free5GC deployment.
- Runtime configuration validation.
- Subscriber provisioning.
- Integration handover.
- Final deployment verification.

The guide is intended for a fresh laboratory
deployment or an authorized reconstruction.

Do not blindly repeat installation commands
against an existing validated environment.

## 2. Prerequisites

The infrastructure prepared in Phase 1 must
already be available.

| Component | Required configuration |
|---|---|
| VM1 IP | 192.168.56.10 |
| VM1 CPU | 4 vCPUs |
| VM1 RAM | 12 GiB |
| VM1 OS | Ubuntu Server 24.04 LTS |
| Kubernetes | K3s v1.34.13+k3s1 |
| Linux kernel | 6.8.0-151-generic |
| Helm | 3.19.0 |
| gtp5g | 0.9.16 |
| Storage provisioner | local-path |
| CNI | Flannel |
| Development | WSL2 Ubuntu |

Additional prerequisites:

- Working SSH access to VM1.
- Authorized GitHub repository access.
- Validated Phase 2 Helm configuration.
- Validated Phase 3 CI implementation.
- Internet access from VM1.
- SCTP kernel support.
- IP forwarding enabled.
- Phase 1 routing and NAT exemptions.

VM2 is not required for Phase 4 reproduction.

See the previous phase documentation:

- [Infrastructure validation](integration/infrastructure-validation.md).
- [Phase 2 reproduction guide](phase-2-reproduction-guide.md).
- [Phase 3 reproduction guide](phase-3-reproduction-guide.md).

## 3. Obtain the validated repository revision

Environment: WSL.

For an authorized repository clone:

```bash
git clone git@github.com:baymik-moh01/auto5g-edge.git
cd auto5g-edge

git fetch origin
git switch --detach c66423b0747b16af33531b735a7c80010ec4ff30

git status -sb
git rev-parse HEAD
```

The historical Phase 4 validated revision is:

c66423b0747b16af33531b735a7c80010ec4ff30

This revision includes the corrected NSSF
configuration and integration contract.

Use a separate clone or worktree when reproducing
the historical deployment.

Do not reset an active development branch.

The Argo CD Application tracks main by default.

For exact historical reproduction, explicitly
select the validated revision before synchronization.

Do not assume that a future main branch contains
the same deployment configuration.

## 4. Verify the repository structure

Environment: WSL.

```bash
ls -l gitops/applications/free5gc-baseline.yaml
ls -l gitops/environments/baseline/values.yaml

ls -l 5g-core/helm/free5gc/Chart.yaml
ls -l 5g-core/validation

ls -l contracts/baseline-v1-integration.md
```

The baseline configuration must remain the
source of truth for the deployment.

Use the dependencies documented in the Phase 3
reproduction guide.

From the repository root, run the same baseline
validation command used by GitHub Actions:

```bash
./5g-core/validation/validate-baseline.sh
```

Expected result: 56/56 configuration checks passed.

Run the NSSF regression tests separately:

```bash
python3 5g-core/validation/test-nssf-regression.py
```

Expected historical results:

- Static baseline validation: 56/56.
- Manual NSSF regression tests: 5/5.

Install the dependencies documented in Phase 3
before executing the validation scripts.

## 5. Verify VM1 infrastructure

Environment: VM1.

```bash
hostname
date -Is

uname -r
nproc
free -h
df -h /

ip -br addr
ip route

sudo systemctl is-active k3s
sudo kubectl get --raw='/readyz'
sudo kubectl get nodes -o wide

sudo kubectl get pods -A
sudo kubectl get storageclass

lsmod | grep -E 'gtp5g|sctp'
modinfo -F version gtp5g

sysctl net.ipv4.ip_forward

sudo systemctl status auto5g-network.service --no-pager
```

Verify the Phase 1 routing and NAT configuration:

```bash
sudo iptables -t nat -S POSTROUTING
```

The expected Pod-to-VM2 source NAT exemption
preserves traffic from 10.42.0.0/24 towards
192.168.56.20 through enp0s8.

Do not create duplicate NAT rules.

Expected prerequisites:

- K3s active.
- Kubernetes API responsive.
- Node Ready.
- System workloads Ready.
- local-path storage available.
- gtp5g and SCTP available.
- IP forwarding enabled.
- Persistent network configuration active.

If the infrastructure is unstable, record the
incident before proceeding with deployment.

## 6. Install Argo CD

Environment: VM1.

This section applies to a fresh installation.

First inspect the current cluster:

```bash
sudo kubectl get namespace argocd
sudo kubectl get pods -n argocd
```

If Argo CD is already correctly installed,
do not reinstall it unnecessarily.

Prepare the pinned installation manifest:

```bash
mkdir -p ~/auto5g-lab/argocd
cd ~/auto5g-lab/argocd

curl -fL   https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.3/manifests/install.yaml   -o install-v3.6.3.yaml

sha256sum install-v3.6.3.yaml
```

The observed manifest SHA-256 during Phase 4 was:

22b404352546b3bd000cd8354de793e8ca748fc8f3b2798cefe397dc4cafef27

Verify the manifest before applying it.

Create the namespace and install Argo CD:

```bash
sudo kubectl create namespace argocd

sudo kubectl apply   --server-side   -n argocd   -f install-v3.6.3.yaml
```

The original installation used server-side apply
with force-conflicts on a fresh namespace.

Do not force field ownership conflicts without
first reviewing the conflicting resources.

Verify the installation:

```bash
sudo kubectl get deployments -n argocd
sudo kubectl get statefulsets -n argocd
sudo kubectl get pods -n argocd
sudo kubectl get services -n argocd
```

Expected result:

Seven Argo CD pods Running and Ready.

## 7. Configure administrative access

### 7.1 Argo CD port-forward

Environment: VM1.

```bash
sudo kubectl port-forward   -n argocd   --address 127.0.0.1   svc/argocd-server 8080:443
```

Keep this terminal open.

Environment: Windows PowerShell.

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8443:127.0.0.1:8080 projet@192.168.56.10
```

Open the browser at:

https://127.0.0.1:8443

Verify the server certificate identity before
accepting a laboratory self-signed certificate.

### 7.2 Initial administrative credentials

Retrieve the initial Argo CD password only
in a private authorized terminal.

Use the initial admin secret on a fresh
installation to obtain the generated password.

After successful login:

- Change the administrative password.
- Verify access with the new password.
- Delete the initial admin secret when appropriate.
- Do not record passwords in documentation.
- Do not include credentials in screenshots.

The initial admin secret was removed during
the original Phase 4 setup.

## 8. Configure private repository access

Environment: VM1.

Create a dedicated SSH deploy key only if
one does not already exist.

```bash
install -d -m 700 ~/.ssh

test ! -e ~/.ssh/argocd_auto5g_edge && ssh-keygen -t ed25519   -f ~/.ssh/argocd_auto5g_edge   -C "auto5g-edge-argocd"   -N ""

chmod 600 ~/.ssh/argocd_auto5g_edge
chmod 644 ~/.ssh/argocd_auto5g_edge.pub

ssh-keygen -lf ~/.ssh/argocd_auto5g_edge.pub
```

Never overwrite an existing deploy key without
reviewing the current repository configuration.

Add the public key to the GitHub repository
as a dedicated read-only deploy key.

Do not enable write access.

Verify the GitHub SSH host key against the
official GitHub SSH fingerprint documentation.

Test repository access with strict host verification:

```bash
GIT_SSH_COMMAND="ssh -i $HOME/.ssh/argocd_auto5g_edge -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes" git ls-remote   git@github.com:baymik-moh01/auto5g-edge.git   refs/heads/main
```

The current repository revision may differ from
the historical Phase 4 revision.

## 9. Register the repository in Argo CD

Environment: VM1.

Inspect existing repository secrets by name only:

```bash
sudo kubectl get secrets -n argocd   -l argocd.argoproj.io/secret-type=repository
```

For a fresh repository registration:

```bash
sudo kubectl create secret generic   auto5g-edge-repository   -n argocd   --from-literal=type=git   --from-literal=name=auto5g-edge   --from-literal=url=git@github.com:baymik-moh01/auto5g-edge.git   --from-file=sshPrivateKey="$HOME/.ssh/argocd_auto5g_edge"

sudo kubectl label secret   auto5g-edge-repository   -n argocd   argocd.argoproj.io/secret-type=repository
```

Verify the repository connection through
the Argo CD user interface.

Expected result:

Repository connection status: Successful.

The private deploy key must never be committed
to Git or displayed in documentation.

## 10. Prepare the GitOps Application

Environment: WSL.

Inspect the validated Application definition:

```bash
cat gitops/applications/free5gc-baseline.yaml

sha256sum gitops/applications/free5gc-baseline.yaml
```

Transfer the Application definition to VM1:

```bash
scp gitops/applications/free5gc-baseline.yaml   projet@192.168.56.10:~/auto5g-lab/argocd/
```

Environment: VM1.

```bash
cd ~/auto5g-lab/argocd

sha256sum free5gc-baseline.yaml
```

Verify the source and destination checksums match.

Expected Application configuration:

| Parameter | Value |
|---|---|
| Application name | free5gc |
| Application namespace | argocd |
| Repository | auto5g-edge |
| Chart path | 5g-core/helm/free5gc |
| Target revision | main by default |
| Destination namespace | free5gc |
| Helm release name | free5gc |
| Synchronization | Manual |
| CreateNamespace | true |

The values file is referenced relative to
the Helm chart directory.

For exact historical reproduction, set the
Application target revision to the validated
commit in the local reproduction manifest.

Record any deviation from the original main
tracking configuration.

## 11. Create the GitOps Application

Environment: VM1.

Validate the Application before applying it:

```bash
sudo kubectl apply   --dry-run=server   --validate=strict   -f free5gc-baseline.yaml
```

For a fresh deployment, create the Application:

```bash
sudo kubectl apply -f free5gc-baseline.yaml

sudo kubectl get applications -n argocd
```

Before the initial synchronization, the expected
application state is OutOfSync with missing
desired resources.

The validated baseline renders 57 managed
Kubernetes resources.

## 12. Synchronize free5GC

Environment: Argo CD user interface.

1. Open the free5gc Application.
2. Verify the repository and desired revision.
3. Inspect the desired resource inventory.
4. Start a manual synchronization.
5. Keep CreateNamespace enabled.
6. Review all synchronization options.
7. Do not enable Force, Replace or Prune
   without an explicit operational reason.
8. Confirm the synchronization.
9. Observe the deployment progress.

Do not repeatedly initiate synchronization
while an existing operation is running.

Environment: VM1.

```bash
sudo kubectl get pods -n free5gc -o wide
sudo kubectl get deployments -n free5gc
sudo kubectl get statefulsets -n free5gc

sudo kubectl get pvc -n free5gc
sudo kubectl get services -n free5gc

sudo kubectl get applications -n argocd
```

Expected deployment results:

- 12 free5GC pods Ready.
- 11 Deployments Available.
- MongoDB StatefulSet Ready.
- MongoDB PVC Bound.
- Application Synced and Healthy.
- 57 managed resources synchronized.

If the terminal watch disconnects, inspect
the existing application state before retrying.

A disconnected watch does not necessarily
mean the synchronization operation failed.

## 13. Verify MongoDB

Environment: VM1.

```bash
sudo kubectl get pod mongodb-0 -n free5gc

sudo kubectl exec -n free5gc mongodb-0 --   mongosh --quiet --eval 'db.adminCommand({ping:1})'

sudo kubectl get pvc -n free5gc
sudo kubectl get pv
```

Expected MongoDB ping result:

ok: 1

Expected PVC:

- Name: datadir-mongodb-0.
- Capacity: 6 GiB.
- Access mode: ReadWriteOnce.
- StorageClass: local-path.
- Status: Bound.

The persistent volume identifier may differ
on a newly reproduced cluster.

Do not delete the PVC to troubleshoot
a temporary connectivity failure.

## 14. Verify NRF registration

Environment: VM1.

Inspect only non-secret registration fields:

```bash
sudo kubectl exec -n free5gc mongodb-0 --   mongosh free5gc --quiet --eval '
    db.NfProfile.aggregate([
      {
        $group: {
          _id: {
            type: "$nfType",
            status: "$nfStatus"
          },
          count: {$sum: 1}
        }
      },
      {$sort: {"_id.type": 1}}
    ]).forEach(printjson)
  '
```

Expected clean baseline inventory:

| NF type | Count |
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

All expected profiles should be REGISTERED.

If the database schema differs, inspect
collection names before adapting the query.

Do not delete registration records simply
because the inventory contains duplicates.

Identify the current and obsolete instances
using runtime identity and registration logs.

Back up the relevant profiles securely and
use the NRF management API only after
confirming which instances are obsolete.

The original cleanup removed exactly two
obsolete AF and AUSF profiles.

## 15. Verify AMF and N2

Environment: VM1.

```bash
sudo kubectl get svc   free5gc-free5gc-amf-amf-n2   -n free5gc

sudo kubectl get endpointslices   -n free5gc   -l kubernetes.io/service-name=free5gc-free5gc-amf-amf-n2   -o wide
```

Resolve the current AMF pod:

```bash
AMF=$(sudo kubectl get pods -n free5gc -o name |   grep '/free5gc-free5gc-amf-amf-' | head -1)

sudo kubectl exec -n free5gc "$AMF" --   cat /proc/net/sctp/eps
```

Expected results:

- NodePort: 31412/SCTP.
- Target port: 38412/SCTP.
- Ready EndpointSlice.
- Active SCTP listener.

External gNB NG Setup is not validated
by the local listener inspection.

## 16. Verify SMF and UPF

Environment: VM1.

Resolve the current pod names:

```bash
SMF=$(sudo kubectl get pods -n free5gc -o name |   grep '/free5gc-free5gc-smf-smf-' | head -1)

UPF=$(sudo kubectl get pods -n free5gc -o name |   grep '/free5gc-free5gc-upf-upf-' | head -1)

sudo kubectl get "$SMF" "$UPF"   -n free5gc -o wide
```

Inspect the UDP sockets:

```bash
sudo kubectl exec -n free5gc "$SMF" --   cat /proc/net/udp

sudo kubectl exec -n free5gc "$UPF" --   cat /proc/net/udp
```

Expected hexadecimal port representations:

- 2265 corresponds to PFCP port 8805.
- 0868 corresponds to GTP-U port 2152.

Inspect association logs:

```bash
sudo kubectl logs -n free5gc "$SMF" |   grep -Ei 'association|PFCP' | tail -30

sudo kubectl logs -n free5gc "$UPF" |   grep -Ei 'association|PFCP' | tail -30
```

Verify initial association establishment.

Historical startup logs and local UDP
sockets are insufficient to prove current
PFCP communication after interruptions.

Verify UPF networking:

```bash
sudo kubectl exec -n free5gc "$UPF" --   ip addr show

sudo kubectl exec -n free5gc "$UPF" --   ip route

sudo kubectl exec -n free5gc "$UPF" --   sysctl net.ipv4.ip_forward

sudo kubectl exec -n free5gc "$UPF" --   iptables -t nat -S
```

Expected:

- UPF GTP interface present.
- Telemetry pool 10.61.0.0/16 routed.
- IP forwarding enabled.
- Baseline NAT configuration present.

Actual GTP-U packet forwarding requires
UE runtime integration.

## 17. Verify the corrected NSSF configuration

The validated repository revision already
includes the NSSF correction from PR 8.

Do not repeat the historical configuration
patch on this corrected revision.

Environment: VM1.

```bash
NSSF=$(sudo kubectl get pods -n free5gc -o name |   grep '/free5gc-free5gc-nssf-nssf-' | head -1)

sudo kubectl exec -n free5gc "$NSSF" --   cat ./config/nssfcfg.yaml
```

Verify:

- PLMN 001/01.
- TAC 000001.
- SST 1.
- SD 000001.
- NSI identifier 11.
- AMF set 3f8.
- Correct NRF registration endpoint.
- No legacy static AMF UUIDs.
- No unintended example slices.

Also verify the current NSSF registration
in the NRF inventory.

Actual UE slice selection is tested later.

## 18. Access the free5GC WebUI

Environment: VM1.

```bash
sudo kubectl get services -n free5gc | grep webui
```

The original WebUI ClusterIP was:

10.43.150.27:5000

A reproduced deployment may have a
different ClusterIP.

Environment: Windows PowerShell.

For the original observed ClusterIP:

```powershell
ssh -N -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -L 127.0.0.1:5501:10.43.150.27:5000 projet@192.168.56.10
```

Replace the ClusterIP with the actual
WebUI service address when necessary.

Open:

http://127.0.0.1:5501/login

Use authorized laboratory credentials.

The SSH transport is encrypted, but the
internal WebUI connection uses HTTP.

The original deployment retained default
WebUI credentials as a laboratory limitation.

Do not expose the WebUI publicly.

## 19. Generate subscriber credentials

Environment: WSL.

Create a private directory outside Git.

```bash
install -d -m 700 ~/.config/auto5g-edge/private
```

For a fresh deployment, generate independent
128-bit authentication keys and OPc values.

```python
import secrets

key = secrets.token_hex(16)
opc = secrets.token_hex(16)
```

The example illustrates the generation method.

Generate and securely retain separate credentials
for CAR01 and CAR02.

Store credentials in owner-only files.

Do not display them in logs, screenshots,
Git commits or shared documentation.

For an existing deployment, do not generate
replacement credentials unless intentionally
reprovisioning both MongoDB and the UE files.

## 20. Provision subscribers

Environment: free5GC WebUI.

Create the following two subscribers:

| Vehicle | SUPI |
|---|---|
| CAR01 | imsi-001010000000001 |
| CAR02 | imsi-001010000000002 |

For each subscriber, configure:

| Parameter | Value |
|---|---|
| Authentication | 5G-AKA |
| Operator code type | OPc |
| Authentication AMF | 8000 |
| Initial SQN | 000000000023 |
| PLMN | 00101 |
| Default SST | 1 |
| Default SD | 000001 |
| DNN | auto5g-telemetry |
| PDU session type | IPv4 |
| UE address | Dynamic |
| Default 5QI | 9 |
| ARP priority | 8 |
| UE UL AMBR | 1 Gbps |
| UE DL AMBR | 2 Gbps |
| Session UL AMBR | 1000 Mbps |
| Session DL AMBR | 1000 Mbps |

Use the independently generated authentication
key and OPc for each subscriber.

Remove unintended example slices, DNNs and
application-specific flow entries.

Do not create duplicate subscribers when
reproducing the configuration on an existing
MongoDB instance.

Verify both subscribers are present.

The original deployment contained 18 relevant
subscription and policy records across the
two subscribers.

Review session management and allowed SSC modes
before runtime integration.

Do not claim that database provisioning
establishes successful 5G-AKA authentication.

## 21. Prepare private UERANSIM configurations

Use the approved Group 2 templates.

Retain the private configurations outside Git:

- ue-car01-baseline.yaml.
- ue-car02-baseline.yaml.

Configure the corresponding:

- SUPI.
- MCC and MNC.
- Authentication key.
- OPc.
- Operator code type.
- AMF field.
- IPv4 session.
- Telemetry DNN.
- Configured and default NSSAI.

Apply owner-only file permissions.

The original local validation passed:

| Validation | Result |
|---|---|
| CAR01 | 16/16 |
| CAR02 | 16/16 |
| Cross-subscriber checks | 3/3 |
| Total | 35/35 |

Repeat these checks on newly generated files.

Verify database credential equality using
a private comparison that reports only
PASS or FAIL without exposing secrets.

This exact database equality check remains
pending in the original Phase 4 deployment.

## 22. Integration handover

Read the integration contract:

[Baseline V1 integration contract](../contracts/baseline-v1-integration.md).

Provide Group 2 with:

- The public integration contract.
- Current AMF N2 endpoint.
- Current UPF N3 endpoint.
- Private CAR01 configuration.
- Private CAR02 configuration.
- Known infrastructure limitations.

The private configurations must be transferred
through an authorized secure channel.

Do not commit private UE configuration files.

Before enabling VM2, verify:

- Group 2 acknowledges receipt.
- The gNB uses AMF NodePort 31412.
- The current UPF Pod IP is known.
- VM2 has the correct Pod network route.
- UE tunnel addressing is compatible.
- Multi-UE tunnel isolation is reviewed.
- Equipment identifiers are reviewed.

The Phase 4 reproduction procedure does
not require launching the gNB or UEs.

## 23. Final validation

Environment: VM1.

```bash
date -Is

sudo systemctl is-active k3s
sudo kubectl get --raw='/readyz'

sudo kubectl get nodes -o wide
sudo kubectl get pods -A

sudo kubectl get deployments -n free5gc
sudo kubectl get statefulsets -n free5gc
sudo kubectl get pvc -n free5gc

sudo kubectl get applications -n argocd
```

Verify the Argo CD resource inventory:

```bash
sudo kubectl get application free5gc -n argocd -o json | python3 -c '
import json
import sys

app = json.load(sys.stdin)
status = app["status"]
resources = status.get("resources", [])

print("Sync:", status["sync"]["status"])
print("Health:", status["health"]["status"])
print("Compared revision:", status["sync"].get("revision"))
print("Resources:", len(resources))
print("Synced:", sum(r.get("status") == "Synced" for r in resources))
'
```

Expected for the pinned Phase 4 baseline:

- Synced.
- Healthy.
- 57 managed resources.
- 57 synchronized resources.

## 24. Record resource consumption

Environment: VM1.

```bash
date -Is

free -h
df -h /
uptime

sudo kubectl top nodes
sudo kubectl top pods -n kube-system
sudo kubectl top pods -n argocd
sudo kubectl top pods -n free5gc

cat /proc/pressure/cpu
cat /proc/pressure/memory
cat /proc/pressure/io
```

Record the observed values and timestamp.

Resource measurements are point-in-time
baseline observations, not performance targets.

If metrics-server is temporarily unavailable,
record the limitation instead of restarting
the infrastructure unnecessarily.

## 25. Infrastructure incident precautions

Inspect recent warnings if instability occurs:

```bash
sudo journalctl -k -b   --since "30 minutes ago"   --no-pager |   grep -Ei 'soft lockup|watchdog|rcu.*stall|clocksource' |   tail -30

sudo kubectl get events -A   --field-selector type=Warning
```

See the dedicated incident report:

[Infrastructure incident](integration/infrastructure-incident.md).

The original infrastructure experienced
unresolved kernel and scheduling anomalies.

Do not change Windows, Hyper-V or VirtualBox
settings as part of routine reproduction.

Reliable QoS benchmarking is deferred until
the execution environment is sufficiently stable.

## 26. Acceptance criteria

| Criterion | Expected result |
|---|---|
| K3s API | Responsive |
| Kubernetes node | Ready |
| System workloads | 3/3 Ready |
| Argo CD workloads | 7/7 Ready |
| free5GC workloads | 12/12 Ready |
| GitOps resources | 57/57 Synced |
| Static configuration | 56/56 passed |
| NSSF regression tests | 5/5 passed |
| MongoDB | Ping successful |
| MongoDB PVC | Bound |
| NRF inventory | 9 unique registrations |
| AMF SCTP | Local listener available |
| PFCP | Initial association established |
| Subscribers | CAR01 and CAR02 provisioned |
| Private UE validation | 35/35 passed |
| Integration contract | Available |
| Infrastructure stability | Independently verified |

If infrastructure stability cannot be
established, the deployment can receive only
conditional functional acceptance.

The remaining runtime requirements are:

- Current PFCP communication.
- Database credential equality.
- Group 2 handover confirmation.
- gNB NG Setup.
- UE authentication and registration.
- PDU session establishment.
- End-to-end user-plane traffic.

## 27. Next phase

After Phase 4 deployment acceptance:

1. Integrate UERANSIM on VM2.
2. Validate CAR01 and CAR02 registration.
3. Establish Telemetry PDU sessions.
4. Validate user-plane connectivity.
5. Integrate the vehicle and Edge application.
6. Introduce the Safety slice.
7. Implement differentiated QoS.
8. Evaluate QoS on stable infrastructure.

The historical Phase 4 results are documented in:

- [Deployment architecture](architecture/phase-4-deployment.md).
- [Validation results](phase-4-validation-results.md).
- [Infrastructure incident](integration/infrastructure-incident.md).

Phase 4 establishes the deployment foundation
for the subsequent integration phases.
