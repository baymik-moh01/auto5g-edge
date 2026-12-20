# Phase 9 — Final Integration Reproduction Guide

## 1. Infrastructure preparation

Start both Hyper-V virtual machines.

Verify connectivity between 5g-ran and 5g-core,
and ensure that both system clocks are synchronized.

On the Core VM:

    sudo systemctl is-active k3s
    sudo kubectl get nodes
    sudo kubectl get applications -n argocd
    sudo kubectl get pods -n free5gc
    sudo kubectl get pods -n auto5g-edge

## 2. Final network configuration

Use the GitOps application:

    gitops/applications/free5gc-slicing-qos.yaml

Synchronize the free5GC application through Argo CD.

Verify that the SMF is associated with the currently
running UPF Pod IP.

Verify the UPF traffic-control configuration:

    sudo kubectl exec -n free5gc \
        deployment/free5gc-free5gc-upf-upf -- \
        tc -s class show dev eth0

## 3. Edge preparation

Stop any existing vehicle agents before resetting Edge.

Restart the Edge deployment to clear previous
in-memory simulation states.

    sudo kubectl rollout restart deployment/auto5g-edge \
        -n auto5g-edge

    sudo kubectl rollout status deployment/auto5g-edge \
        -n auto5g-edge --timeout=120s

Wait until the Edge health endpoint responds successfully.

    curl -fsS http://10.43.250.218:8000/health

Verify that /events and /vehicles are empty.

The ClusterIP above is the address used in the
validated laboratory deployment.

## 4. Dashboard access

From Windows PowerShell, establish an SSH tunnel:

    ssh -N -L 8090:10.43.250.218:8000 projet@CORE_VM_IP

Replace CORE_VM_IP with the reachable Core VM address.

Open http://localhost:8090 in the browser.

Select the live Edge API source.

## 5. Start the gNB

On the RAN VM:

    cd ~/auto5g-phase7
    rm -f .phase9-start

    UERANSIM_DIR="$HOME/auto5g-lab/UERANSIM" \
    bash ueransim/scripts/start_gnb.sh two-slices

Wait until NG Setup succeeds.

## 6. Start both vehicles

In separate RAN VM terminals, execute the following
command, first with CAR-01 and then with CAR-02.

    cd ~/auto5g-phase7

    sudo env \
        UERANSIM_DIR="$HOME/auto5g-lab/UERANSIM" \
        PYTHON_BIN="$HOME/auto5g-phase6/.venv/bin/python" \
        EDGE_URL="http://10.43.250.218:8000" \
        START_GATE="$HOME/auto5g-phase7/.phase9-start" \
        GATE_TIMEOUT=300 \
        bash ueransim/scripts/start_vehicle.sh CAR-01 two-slices

The Python environment must contain the vehicle-agent
dependencies, and private subscriber configurations
must be available.

Adapt local installation paths if necessary.

Wait for both vehicles to report READY.

## 7. Verify and release the vehicles

    ip -br -4 addr | grep car
    ip -4 rule

Four UE tunnel interfaces are expected.

Release both vehicles:

    touch ~/auto5g-phase7/.phase9-start

Observe the live dashboard, collision warning,
SLOW_DOWN and RESUME commands.

## 8. Collect evidence

On the Core VM, export the /events and /vehicles
responses, Argo CD health status and QoS counters.

Record the dashboard demonstration.

Verify that both commands completed and both
vehicles reached their destinations.

## 9. Validate stale-data handling

Stop CAR-01 without stopping CAR-02 or the gNB.

Wait until the dashboard marks CAR-01 as STALE.

Verify that CAR-02 remains active and that the
Edge API remains healthy.

## 10. Clean shutdown

Stop CAR-02 and then the gNB using Ctrl+C.

Remove the synchronization gate and verify cleanup.

    rm -f ~/auto5g-phase7/.phase9-start
    pgrep -a -x nr-gnb || true
    pgrep -a -x nr-ue || true
    pgrep -af '[v]ehicles/src/agent.py' || true
    ip -br -4 addr | grep car || true
    ip -4 rule
