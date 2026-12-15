# Auto5G Edge — Phase 5 Reproduction Guide

## 1. Objective

Reproduce the functional Baseline V1 integration
between the Kubernetes-based free5GC Core and
two independent UERANSIM vehicle UEs.

This guide covers infrastructure readiness,
transport networking, subscriber preparation,
UERANSIM integration, policy routing,
user-plane validation and incident recovery.

Do not execute installation or recovery commands
against an already functional environment
without an explicit operational reason.

## 2. Prerequisites

| Component | Configuration |
|---|---|
| Core VM | Ubuntu Server 24.04 LTS |
| RAN VM | Ubuntu Server 24.04 LTS |
| Kubernetes | K3s v1.34.13+k3s1 |
| free5GC | v4.2.2 |
| UERANSIM | v3.3.0 |
| gtp5g | v0.9.16 |
| Validated Core kernel | 6.8.0-155-generic |
| CNI | Flannel |
| GitOps | Argo CD |
| Development environment | WSL2 Ubuntu |

Phase 4 deployment must already be available.

References:

- [Phase 4 reproduction guide](phase-4-reproduction-guide.md).
- [Infrastructure validation](integration/infrastructure-validation.md).
- [Baseline integration contract](../contracts/baseline-v1-integration.md).
- [UERANSIM documentation](../ueransim/README.md).

The historical Phase 4 kernel was 6.8.0-151-generic.

Phase 5 required gtp5g compatibility with the
updated 6.8.0-155-generic kernel.

## 3. Repository Preparation

Environment: WSL.

```bash
cd ~/projects/auto5g-edge

git fetch origin
git status -sb
git rev-parse HEAD
```

The documentation base revision is 25c85d1.

This reference does not necessarily identify
the exact deployed Argo CD revision.

For historical reproduction at revision 25c85d1, the gNB template was named `gnb.yaml`. On the updated branch use `gnb-baseline.yaml` (single slice); the two-slice template is separate. The following commands target the updated branch. For exact historical reproduction use a separate worktree at 25c85d1.

Verify the required files:

```bash
ls -l ueransim/configs/gnb-baseline.yaml
ls -l ueransim/configs/ue-car01-baseline.yaml
ls -l ueransim/configs/ue-car02-baseline.yaml

ls -l infrastructure/networking/auto5g-network.sh
ls -l infrastructure/gtp5g/install.sh

ls -l contracts/baseline-v1-integration.md
```

Use a separate clone or worktree for
historical reconstruction when necessary.

Do not reset an active development branch.

## 4. Infrastructure Topology

| Component | Address |
|---|---|
| VM1 Core | 192.168.56.10 |
| VM2 RAN | 192.168.56.20 |
| Kubernetes Pod CIDR | 10.42.0.0/16 |
| Single-node Pod subnet | 10.42.0.0/24 |
| Kubernetes Service CIDR | 10.43.0.0/16 |
| Telemetry UE pool | 10.61.0.0/16 |
| AMF N2 | 192.168.56.10:31412/SCTP |
| gNB N3 | 192.168.56.20:2152/UDP |
| Simulated radio | 127.0.0.1:4997/UDP |

The UPF Pod IP is dynamically allocated.

The final Phase 5 observed address was
10.42.0.97.

The integration contract contains the older
observed address 10.42.0.27.

Always discover the current UPF address.

## 5. Verify VM1 Infrastructure

Environment: VM1.

```bash
hostname
date -Is
uname -r

free -h
ip -br addr
ip route

sudo systemctl is-active k3s
sudo kubectl get --raw='/readyz'

sudo kubectl get nodes -o wide
sudo kubectl get pods -A

lsmod | grep -E 'gtp5g|sctp'
modinfo -F version gtp5g

sysctl net.ipv4.ip_forward
```

Expected results:

- Kubernetes API responsive.
- Kubernetes node Ready.
- free5GC workloads Ready.
- gtp5g available.
- SCTP support available.
- IPv4 forwarding enabled.

If gtp5g is missing following a kernel upgrade,
inspect the current kernel and module status.

The repository provides:

    infrastructure/gtp5g/install.sh

This script installs the current kernel headers,
builds gtp5g v0.9.16 and loads the modules.

Inspect the script before authorized execution.

Do not rebuild an already functional module.

## 6. Verify free5GC Core Readiness

Environment: VM1.

```bash
sudo kubectl get pods -n free5gc -o wide
sudo kubectl get deployments -n free5gc
sudo kubectl get statefulsets -n free5gc
sudo kubectl get pvc -n free5gc
sudo kubectl get services -n free5gc

sudo kubectl get applications -n argocd
```

The baseline contains 12 free5GC pods.

Verify the application synchronization
and health status.

Record the synchronized revision:

```bash
sudo kubectl get application free5gc \
  -n argocd \
  -o jsonpath='{.status.sync.revision}'

echo
```

Discover the SMF and UPF pods:

```bash
SMF=$(sudo kubectl get pods -n free5gc -o name |
  grep '/free5gc-free5gc-smf-smf-' | head -1)

UPF=$(sudo kubectl get pods -n free5gc -o name |
  grep '/free5gc-free5gc-upf-upf-' | head -1)

sudo kubectl get "$SMF" "$UPF" \
  -n free5gc -o wide

UPF_IP=$(sudo kubectl get "$UPF" \
  -n free5gc \
  -o jsonpath='{.status.podIP}')

echo "Current UPF IP: $UPF_IP"
```

If multiple pods match, select the current
Ready instance before continuing.

Inspect PFCP association:

```bash
sudo kubectl logs -n free5gc "$SMF" |
  grep -Ei 'PFCP|association' | tail -30

sudo kubectl logs -n free5gc "$UPF" |
  grep -Ei 'PFCP|association' | tail -30
```

Historical association logs alone do not
prove current PFCP functionality.

Verify the AMF N2 endpoint:

```bash
sudo kubectl get svc \
  free5gc-free5gc-amf-amf-n2 \
  -n free5gc

sudo kubectl get endpointslices \
  -n free5gc \
  -l kubernetes.io/service-name=free5gc-free5gc-amf-amf-n2
```

Expected:

- NodePort 31412/SCTP.
- Target port 38412/SCTP.
- Ready AMF endpoint.

Verify NRF registration consistency using
the Phase 4 reproduction procedure.

Expected clean inventory: nine registered
network function profiles.

## 7. Verify Transport Networking

### 7.1 VM1 Forwarding and NAT

Environment: VM1.

```bash
sysctl net.ipv4.ip_forward

sudo iptables -t nat -S POSTROUTING

sudo systemctl status \
  auto5g-network.service --no-pager
```

Verify the expected NAT exemption:

```bash
sudo iptables -w -t nat -C POSTROUTING \
  -s 10.42.0.0/24 \
  -d 192.168.56.20/32 \
  -o enp0s8 \
  -j ACCEPT
```

Verify rule ordering as well.

The exemption preserves Pod source addresses
for traffic sent towards VM2.

The repository script is:

    infrastructure/networking/auto5g-network.sh

The script inserts the NAT exemption only
when the exact rule is absent.

It does not configure VM2 routes or
UE source-based policy routing.

Do not insert duplicate rules.

### 7.2 VM2 Transport Route

Environment: VM2.

```bash
hostname
ip -br addr
ip route

ping -c 3 192.168.56.10

ip route show 10.42.0.0/24
```

Expected transport route:

    10.42.0.0/24 via 192.168.56.10

For an authorized reconstruction only,
if the route is missing and no conflict exists:

```bash
sudo ip route add 10.42.0.0/24 \
  via 192.168.56.10
```

This is a runtime route.

Verify persistence separately.

Set UPF_IP on VM2 to the current address
discovered on VM1.

```bash
ip route get "$UPF_IP"
```

Traffic towards the UPF Pod must use VM1
as its transport gateway.

## 8. Prepare Subscribers

Reuse the provisioning procedure from Phase 4.

| Vehicle | SUPI |
|---|---|
| CAR-01 | imsi-001010000000001 |
| CAR-02 | imsi-001010000000002 |

| Parameter | Value |
|---|---|
| Authentication | 5G-AKA |
| Operator code type | OPC |
| Authentication AMF | 8000 |
| MCC | 001 |
| MNC | 01 |
| TAC | 1 |
| SST | 1 |
| SD | 000001 |
| DNN | auto5g-telemetry |
| Session type | IPv4 |
| Default 5QI | 9 |
| IP allocation | Dynamic |

Both subscribers must retain independent
authentication credentials.

Do not create duplicate subscriber records.

Reuse existing authorized private credentials.

Do not regenerate credentials unless
intentionally reprovisioning the subscribers.

Never expose authentication keys or OPc values
in documentation, screenshots or Git.

## 9. Prepare UERANSIM

Environment: VM2.

The validated version is v3.3.0.

Locate the existing compiled installation:

```bash
find "$HOME" -maxdepth 5 \
  -type f -name nr-gnb 2>/dev/null

find "$HOME" -maxdepth 5 \
  -type f -name nr-ue 2>/dev/null
```

From the actual UERANSIM source directory:

```bash
git describe --tags --always
git status -sb

ls -l build/nr-gnb
ls -l build/nr-ue
ls -l build/nr-cli
```

Verify TUN availability:

```bash
test -c /dev/net/tun &&
  echo "TUN device available"

lsmod | grep sctp
```

For a fresh installation, use the approved
UERANSIM v3.3.0 source-build procedure.

The exact historical installation commands
and source directory require confirmation.

Do not replace the existing validated
installation unnecessarily.

## 10. Prepare Private Runtime Configurations

The tracked templates are:

    ueransim/configs/gnb-baseline.yaml
    ueransim/configs/ue-car01-baseline.yaml
    ueransim/configs/ue-car02-baseline.yaml

For fresh configuration preparation,
from the repository root:

```bash
install -d -m 700 ueransim/private

cp -n ueransim/configs/gnb-baseline.yaml \
  ueransim/private/gnb.yaml

cp -n ueransim/configs/ue-car01-baseline.yaml \
  ueransim/private/

cp -n ueransim/configs/ue-car02-baseline.yaml \
  ueransim/private/

chmod 600 ueransim/private/*.yaml
```

Do not overwrite existing validated files.

Complete the private UE configurations
with credentials supplied by Group 1.

Verify Git exclusion:

```bash
git check-ignore \
  ueransim/private/ue-car01-baseline.yaml

git check-ignore \
  ueransim/private/ue-car02-baseline.yaml
```

Check unresolved placeholders without
displaying credential values:

```bash
grep -l CHANGE_ME \
  ueransim/private/ue-car01-baseline.yaml \
  ueransim/private/ue-car02-baseline.yaml
```

Expected: no matching filenames.

This check does not prove credential equality.

### 10.1 gNB Configuration

| Parameter | Value |
|---|---|
| mcc | 001 |
| mnc | 01 |
| tac | 1 |
| linkIp | 127.0.0.1 |
| ngapIp | 192.168.56.20 |
| gtpIp | 192.168.56.20 |
| AMF address | 192.168.56.10 |
| AMF port | 31412 |

The tracked template advertises both
Telemetry and Safety slices.

Only Telemetry is functionally validated.

The UPF address is provided through
5G Core session signaling.

It is not statically configured in the gNB YAML.

### 10.2 UE Configuration

Both private configurations must contain:

- Correct and distinct SUPIs.
- Matching authentication key and OPc.
- PLMN 001/01.
- Local gNB search address 127.0.0.1.
- One IPv4 PDU session.
- DNN auto5g-telemetry.
- SST 1 and SD 000001.
- Consistent configured and default NSSAI.

The public templates contain duplicate
IMEI and IMEISV values.

Review equipment identity uniqueness
before a new reproduction.

The public templates use a /24 TUN netmask
and disable network namespaces.

Inspect the actual private runtime settings.

Do not assume the public templates alone
reproduce the accepted network configuration.

The two-slice templates are outside
the validated Phase 5 baseline.

## 11. Start the gNB

Environment: VM2.

Set UERANSIM_DIR and CONFIG_DIR to the
actual installation and private configuration
directories.

```bash
cd "$UERANSIM_DIR"

build/nr-gnb -c "$CONFIG_DIR/gnb.yaml"
```

Keep the terminal open.

Expected runtime events:

- SCTP connection established.
- NG Setup Request transmitted.
- NG Setup Response received.
- Successful NGAP setup.

Inspect AMF logs if NG Setup fails.

Do not launch duplicate gNB instances.

Start the UEs only after successful NG Setup.

## 12. Start CAR-01 and CAR-02

Environment: VM2.

Use separate terminals and define the
directory variables in each terminal.

Terminal 1:

```bash
cd "$UERANSIM_DIR"

sudo build/nr-ue \
  -c "$CONFIG_DIR/ue-car01-baseline.yaml"
```

Terminal 2:

```bash
cd "$UERANSIM_DIR"

sudo build/nr-ue \
  -c "$CONFIG_DIR/ue-car02-baseline.yaml"
```

Verify independently for both vehicles:

- Successful authentication.
- Successful registration.
- IPv4 PDU session established.
- UE TUN interface created.

Historical Phase 5 observations:

| Vehicle | IPv4 address | TUN |
|---|---|---|
| CAR-01 | 10.61.0.1 | uesimtun0 |
| CAR-02 | 10.61.0.2 | uesimtun1 |

Addresses and interface names may change.

Always discover the current mapping.

## 13. Verify UE Policy Routing

Environment: VM2.

```bash
ip -br addr
ip -4 addr show

ip rule show
ip route show table all

cat /etc/iproute2/rt_tables
```

The final Phase 5 validation used
source-based routing tables:

| Vehicle | Routing table |
|---|---|
| CAR-01 | rt_uesimtun0 |
| CAR-02 | rt_uesimtun1 |

Inspect both tables:

```bash
ip route show table rt_uesimtun0
ip route show table rt_uesimtun1
```

Each UE source address must select its
corresponding TUN interface.

The exact original routing table IDs,
priorities and route creation commands
require additional runtime evidence.

Capture the existing routing configuration
before performing any authorized changes.

Do not remove unrelated routing rules.

Do not modify the management default route.

## 14. Validate Individual UE Connectivity

Environment: VM2.

Set TARGET to the authorized Data Network
destination used for validation.

Set UE1_IP and UE2_IP to the actual
allocated UE addresses.

Verify routing:

```bash
ip route get "$TARGET" from "$UE1_IP"
ip route get "$TARGET" from "$UE2_IP"
```

Expected: the corresponding UE TUN interface
is selected for each source address.

Execute individual connectivity tests:

```bash
ping -I "$UE1_IP" -c 10 "$TARGET"

ping -I "$UE2_IP" -c 10 "$TARGET"
```

Correlate successful replies with
UPF and N3 observations.

A normal VM2 management ping is insufficient
to validate the 5G user plane.

The exact historical ICMP destination
requires confirmation from validation logs.

## 15. Validate Concurrent UE Connectivity

Environment: VM2.

Use the verified destination and both
current UE source addresses.

```bash
mkdir -p "$HOME/auto5g-lab/evidence/phase-5"

EVIDENCE="$HOME/auto5g-lab/evidence/phase-5"

ping -I "$UE1_IP" -c 60 "$TARGET" \
  > "$EVIDENCE/car01-concurrent-ping.log" 2>&1 &
PID1=$!

ping -I "$UE2_IP" -c 60 "$TARGET" \
  > "$EVIDENCE/car02-concurrent-ping.log" 2>&1 &
PID2=$!

RESULT1=0
RESULT2=0

wait "$PID1" || RESULT1=$?
wait "$PID2" || RESULT2=$?

echo "CAR-01 exit status: $RESULT1"
echo "CAR-02 exit status: $RESULT2"

tail -5 "$EVIDENCE/car01-concurrent-ping.log"
tail -5 "$EVIDENCE/car02-concurrent-ping.log"
```

Historical acceptance result:

| Metric | Result |
|---|---|
| Concurrent requests | 120 |
| Successful responses | 120 |
| Packet loss | 0% |

Inspect the actual packet counts.

A successful ping exit status alone
does not establish zero packet loss.

This test validates concurrent connectivity,
not differentiated QoS.

## 16. Inspect N3 and UPF Evidence

Environment: VM1.

```bash
UPF=$(sudo kubectl get pods -n free5gc -o name |
  grep '/free5gc-free5gc-upf-upf-' | head -1)

sudo kubectl exec -n free5gc "$UPF" -- \
  ip -s link

sudo kubectl exec -n free5gc "$UPF" -- \
  ip route
```

Record interface counters before and after
the concurrent connectivity test.

For an authorized laboratory packet capture:

```bash
sudo timeout 30 tcpdump \
  -ni enp0s8 \
  'udp port 2152 and host 192.168.56.20'
```

Generate authorized UE traffic while
the capture is running.

Expected observations:

- GTP-U traffic between gNB and UPF.
- UPF interface counter increments.
- Bidirectional packet forwarding.
- No unexpected error counter growth.

The historical UPF TX error counter was 10
and remained stable during final validation.

Store packet captures securely.

Do not commit raw captures without authorization.

## 17. Troubleshooting and Recovery

Refer to:

[Phase 5 recovery and incident report](integration/phase-5-recovery-and-incidents.md).

| Symptom | First checks |
|---|---|
| NG Setup failure | AMF endpoint, SCTP, VM connectivity |
| Authentication failure | SUPI, credentials, subscriber |
| PDU session failure | DNN, NSSAI, SMF, PFCP |
| Missing TUN | Session state, TUN device |
| One UE unreachable | Source routing, TUN mapping |
| Both UEs unreachable | UPF, gtp5g, N3 route, NAT |
| Duplicate NRF profiles | NF identity and registration |
| DNAI/PCC errors | SMF and PCF configuration |
| Kernel soft lockup | Kernel logs, infrastructure health |

Inspect kernel warnings:

```bash
sudo journalctl -k -b \
  --since "30 minutes ago" \
  --no-pager |
  grep -Ei 'soft lockup|watchdog|rcu.*stall|clocksource'
```

Inspect Kubernetes warnings:

```bash
sudo kubectl get events -A \
  --field-selector type=Warning
```

Do not perform uncontrolled restarts.

Do not delete MongoDB data or persistent volumes.

Do not remove subscribers during NRF recovery.

Avoid unnecessary Argo CD Force, Replace
or Prune operations.

Repeat the relevant tests after recovery.

## 18. Acceptance Criteria

| Criterion | Expected result |
|---|---|
| Kubernetes API | Responsive |
| Core workloads | Ready |
| NRF profiles | Consistent |
| AMF N2 | Available |
| SMF-UPF PFCP | Functional |
| gNB NG Setup | Successful |
| CAR-01 registration | Successful |
| CAR-02 registration | Successful |
| CAR-01 PDU session | Established |
| CAR-02 PDU session | Established |
| UE addresses | Distinct |
| UE address pool | 10.61.0.0/16 |
| UE routing | Independent |
| Concurrent ICMP responses | 120/120 |
| Packet loss | 0% |
| N3 user-plane traffic | Observed |
| UPF error counter growth | None during test |

Acceptance applies to the tested runtime
configuration and observed test interval.

Record any deviations.

Full reproduction requires execution
of these criteria on the target deployment.

## 19. Known Limitations

- Only Telemetry is functionally accepted.
- The radio network is simulated.
- Both UEs share one gNB and one UPF.
- No high availability is implemented.
- Runtime Pod addresses can change.
- Full restart resilience is not validated.
- DNAI and PCC errors remain unresolved.
- Reliable QoS benchmarking is deferred.
- Multi-slice isolation is not validated.
- Application-level communication is not validated.
- Exact historical routing reconstruction
  commands require additional evidence.

Successful ICMP traffic does not demonstrate
application correctness or policy enforcement.

## 20. Conclusion

Phase 5 establishes a functional single-slice
5G integration baseline for two vehicle UEs.

This baseline provides the foundation
for Phase 6 Edge application integration.

The next phase must associate each vehicle
application with its intended UE interface
and validate communication with the Edge server.

Preserve the existing functional baseline.

Document all subsequent infrastructure changes.

References:

- [Phase 5 architecture](architecture/phase-5-ran-integration.md).
- [Phase 5 recovery and incidents](integration/phase-5-recovery-and-incidents.md).
- [Phase 5 validation results](phase-5-validation-results.md).
- [Phase 5 report](reports/phase-5-report.md).
