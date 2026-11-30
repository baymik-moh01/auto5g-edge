# Network contract v1.0

## Infrastructure
| Component | Value |
|---|---|
| VM1 | Ubuntu Server, 12 GiB RAM; K3s, free5GC, MongoDB, shared UPF, Argo CD, FastAPI and static dashboard |
| VM2 | Ubuntu Server, 3 GiB RAM; UERANSIM gNB, UEs, vehicle agents and QoS clients |
| VM1 host-only | 192.168.56.10/24 |
| VM2 host-only | 192.168.56.20/24 (verify on VM2) |
| Internet | NAT via enp0s3; host-only enp0s8 has no default gateway |
| CI | GitHub-hosted runners; images in GHCR |

No additional VM, Grafana, Redis, PostgreSQL or second UPF initially. One active lab deployment. Windows hosts browser and SSH administration. Validate kernel compatibility and memory before claiming stack fits.

## 5G parameters
| Parameter | Value |
|---|---|
| MCC | 001 (string) |
| MNC | 01 (two digits, string) |
| TAC | 1 (lab) |
| Safety S-NSSAI | SST 2, SD 000002 (six hexadecimal digits) |
| Safety DNN / UE pool | auto5g-safety / 10.60.0.0/16 |
| Telemetry S-NSSAI | SST 1, SD 000001 |
| Telemetry DNN / UE pool | auto5g-telemetry / 10.61.0.0/16 |
| Baseline V1 | Telemetry slice only; both application streams use this session |
| V2 | Both slices, no additional experimental QoS enforcement |
| V3 | Both slices, verified QoS enforcement |

CAR-01 and CAR-02 each map to a unique provisioned SUPI. Group 1 allocates subscriber identities and supplies authentication parameters privately. Never commit real keys or OP/OPc. Additional UEs require unique subscriber profiles.

## Interfaces and endpoint registry
| Interface | Transport | Reachable endpoint |
|---|---|---|
| N2 gNB → AMF | NGAP/SCTP 38412 | TBD by Group 1 |
| N3 gNB ↔ UPF | GTP-U/UDP 2152 | TBD by Group 1 |
| N4 SMF ↔ UPF | PFCP/UDP 8805 | TBD by Group 1 |
| N6 UPF ↔ data network | IP, bidirectional routing | TBD by Group 1 |
| Edge application | HTTP, container port 8000 | N6 URL TBD |
| iPerf3 server | TCP/UDP, default port 5201 | N6 address TBD |
| Dashboard | HTTP via management access | URL TBD |
| Local mock | HTTP | http://127.0.0.1:8000 |

VM host-only addresses are not automatically AMF/UPF endpoints. Select supported network exposure for the pinned Helm chart and verify reachability and return routes to both UE pools. Check pool overlap with host, VPN, Pod and Service networks before deployment.

## Vehicle network integration
- Configure EDGE_URL, SAFETY_SOURCE_IP and TELEMETRY_SOURCE_IP per vehicle; discover TUN interface names and assigned IPs dynamically. Use explicit binding AND valid routing; never silently fall back to management LAN. In baseline mode both source bindings refer to the same session.
- Each UE requests both configured S-NSSAI/DNN pairs in V2/V3. Group 1 aligns AMF, SMF, NSSF, UPF and subscriber profiles; Member 2 aligns gNB/UE configurations.
- Verify registration, PDU acceptance, assigned pool addresses, bidirectional HTTP and iPerf3 through N6. Capture on UE/UPF interfaces to prove traversal. Dashboard management traffic is not evidence of 5G traversal.
- Shared UPF and different 5QI values do not prove priority. Verify supported QER/AMBR enforcement or use Linux tc at a controlled N6 bottleneck with appropriate source/destination classification for the tested direction. Record rules and counters.
- Record pinned K3s, Helm chart, free5GC, gtp5g and UERANSIM versions after compatibility testing (TBD). UERANSIM does not reproduce physical radio scheduling.
