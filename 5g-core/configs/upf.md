# UPF — User Plane Function

## 1. Objective

The UPF forwards user traffic between the UERANSIM
gNB and the data network containing the future
Edge application.

## 2. Configuration parameters

| Parameter | Value |
|---|---|
| Architecture | Single UPF |
| Replicas | 1 |
| DNN | auto5g-telemetry |
| UE IP pool | 10.61.0.0/16 |
| GTP-U forwarder | gtp5g |
| Multus | Disabled |
| Image version | v4.2.2 |

## 3. Configuration implementation

The UPF configuration is maintained in:

gitops/environments/baseline/values.yaml

The upstream UPF templates remain unchanged.

The configuration uses POD_IP_ADDR as a placeholder
for the dynamic Kubernetes Pod IP address.

The startup wrapper:

1. Determines the current Pod IP address.
2. Copies the UPF configuration to /tmp/upfcfg.yaml.
3. Replaces the POD_IP_ADDR placeholder.
4. Checks for the upfgtp interface with a bounded wait.
5. Configures forwarding and NAT.
6. Starts the UPF process.

The actual startup sequence must be tested at runtime.

## 4. Network interfaces

### N3 — GTP-U

- Protocol: UDP
- Port: 2152
- Endpoint: Dynamic UPF Pod IP

The gNB communicates directly with the UPF Pod.

VM2 has a route toward the Kubernetes Pod subnet
through VM1, configured during Phase 1.

### N4 — PFCP

- Protocol: UDP
- Port: 8805
- Service type: Headless
- ClusterIP: None
- Service name: free5gc-free5gc-upf-upf-service

The SMF resolves this Service to obtain the UPF Pod IP.

### N6 — Data network

User traffic is forwarded through eth0.

The UPF applies source NAT using the equivalent rule:

    iptables -t nat -A POSTROUTING \
      -s 10.61.0.0/16 -o eth0 -j MASQUERADE

This allows outgoing UE traffic to use the UPF Pod IP.

NAT may hide the original UE address from the
Edge application. QoS classification based on UE
addresses should therefore occur before NAT.

## 5. Security and kernel requirements

- gtp5g kernel module installed on VM1.
- NET_ADMIN capability.
- IPv4 forwarding enabled.
- Pod sysctl net.ipv4.ip_forward set to 1.
- allowPrivilegeEscalation disabled.

Kubelet authorization for the forwarding sysctl
was verified during Phase 2.

## 6. Resource allocation

| Resource | Request | Limit |
|---|---|---|
| CPU | 500m | 1000m |
| Memory | 512Mi | 1024Mi |

## 7. Validation

Inspect the rendered ConfigMap:

free5gc-free5gc-upf-upf-configmap

Verify:

- Dynamic IP placeholders.
- GTP-U configuration.
- PFCP configuration.
- DNN and UE subnet.
- Container startup command.
- NAT configuration.
- Security context.
- Headless Service configuration.
- Resource allocation.

## 8. Validation results

UPF and PFCP Service validation: 15/15 passed.

Cross-component consistency with SMF: PASS.

Kubernetes API validation: PASS.

## 9. Remaining runtime tests

- UPF startup.
- gtp5g interface creation.
- PFCP association.
- GTP-U packet forwarding.
- UE traffic NAT.
- Bidirectional application connectivity.
- Recovery after UPF Pod recreation.
- QoS classification before NAT.

The UPF has not yet been deployed.
