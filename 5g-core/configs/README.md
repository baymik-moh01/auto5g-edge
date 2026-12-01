# Auto5G Edge — Network Function Configuration

## Objective

This directory documents the configuration of each
component of the free5GC baseline.

The actual configurations are maintained in:

- 5g-core/helm/free5gc/
- gitops/environments/baseline/values.yaml

The documentation explains configuration decisions,
implementation procedures, validation and limitations.

## Components

| Component | Documentation |
|---|---|
| AMF | [amf.md](amf.md) |
| SMF | [smf.md](smf.md) |
| UPF | [upf.md](upf.md) |
| NRF | [nrf.md](nrf.md) |
| AUSF | [ausf.md](ausf.md) |
| NSSF | [nssf.md](nssf.md) |
| MongoDB | [mongodb.md](mongodb.md) |
| WebUI | [webui.md](webui.md) |
| UDM, UDR, PCF, CHF | [other-network-functions.md](other-network-functions.md) |

## Configuration principles

- Single source of truth in Git.
- Environment-specific Helm values.
- Minimal modifications to the upstream chart.
- Reproducible configuration.
- Automated validation before deployment.
- No real credentials stored in Git.
- Deployment managed through Argo CD.

## Current environment

Baseline V1 uses a single UPF and one telemetry slice.

Static configuration validation has passed.
Runtime validation will take place after deployment.
