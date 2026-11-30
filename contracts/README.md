# Auto5G Edge — Integration contracts v1.0

Status: leader-issued development baseline. The five files in this directory are the shared source of truth. Values marked TBD must be supplied by Group 1 after validation; do not invent them. All changes affecting an interface require leader approval and review by affected contributors through a pull request.

| File | Owners / users |
|---|---|
| network.md | Group 1, Member 2, Member 4 |
| simulation.md | Group 1, Member 2, Member 3 |
| api.md | Group 1, Member 2, Member 3, Member 4 |
| qos-protocol.md | Group 1, Member 2, Member 4 |

## Responsibilities and handoff
- Group 1 (two people): infrastructure, Core, slicing, QoS configuration, GitOps, Edge.
- Member 2: UERANSIM and Python vehicles.
- Member 3: 2D dashboard and application integration tests (edge/tests/ for backend integration tests).
- Member 4: measurement tools, experiments and analysis.
- All contributors deliver source, sanitized configuration templates, pinned dependency versions, exact start/test commands, test evidence and remaining limitations.
- Work on feature branches; open reviewed pull requests to main. Enable required CI checks where supported. No direct edits to live configuration during experiments. Record Git revision. Never commit subscriber secrets, tokens or kubeconfigs.
- Group 1 maintains V1 baseline, V2 slicing, V3 slicing plus QoS; only one active configuration at a time. Argo CD watches the approved deployment path; rollback via Git revert and verify sessions again.

## Integration gates (two weeks)
1. First days: validate VM network, kernel prerequisites and K3s; start independent mock development.
2. End of week 1: first UE/PDU and actual N6 traffic; save baseline; simulator, Edge and dashboard tested locally.
3. Early week 2: two slices per UE, traffic binding, end-to-end commands and dashboard.
4. Mid week 2: verified QoS enforcement and comparable measurements.
5. Final two days: freeze versions, rerun demonstration, finish graphs and documentation.

Definition of done: two vehicles with two sessions each; real traffic on both slices; Edge risk detection, command delivery and execution ACK; dashboard reflects real state; GitOps update demonstrated; QoS results documented. Report failures rather than claiming unverified functionality.
