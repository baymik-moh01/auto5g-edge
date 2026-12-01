# Auto5G Edge Networking

## Network addressing

| Component | Address |
|---|---|
| Core VM | 192.168.56.10/24 |
| RAN VM | 192.168.56.20/24 |
| Kubernetes cluster Pod CIDR | 10.42.0.0/16 |
| Core node Pod CIDR | 10.42.0.0/24 |
| Kubernetes Service CIDR | 10.43.0.0/16 |
| Kubernetes DNS | 10.43.0.10 |

Both VMs use:
- enp0s3: VirtualBox NAT for Internet access.
- enp0s8: Host-only network for inter-VM communication.

## Core VM configuration

Enable persistent IP forwarding:

    sudo install -m 644 99-auto5g.conf /etc/sysctl.d/
    sudo sysctl --system

After K3s installation, install the NAT script and service:

    sudo install -m 755 auto5g-network.sh /usr/local/sbin/
    sudo install -m 644 auto5g-network.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now auto5g-network.service

## RAN VM configuration

The RAN VM must have a route to the Kubernetes node Pod CIDR.

    sudo install -m 600 99-auto5g-route.yaml /etc/netplan/
    sudo netplan generate
    sudo netplan try

## NAT exception

Flannel normally masquerades outgoing Pod traffic.

The targeted NAT exception preserves the original Pod source
address when traffic is sent to the RAN VM.

This is required by our chosen direct Pod routing architecture.

## Validation

- Inter-VM ICMP connectivity.
- RAN VM to Kubernetes Pod connectivity.
- Bidirectional UDP communication.
- Original Pod source IP and source port preservation.
- Persistent static route after configuration.
- NAT exception present after VM reboot.

Actual SCTP/NGAP and GTP-U protocol operation will be validated
during free5GC and UERANSIM integration.
