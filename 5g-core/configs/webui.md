# free5GC WebUI — Subscriber Administration

## 1. Objective

Provide an administrative interface for managing
subscribers and network configuration.

The WebUI will be used to provision the simulated
vehicle subscribers during integration.

## 2. Configuration

| Parameter | Value |
|---|---|
| Service name | webui-service |
| Service type | ClusterIP |
| Port | 5000 |
| Database | free5gc |
| Database URI | mongodb://mongodb:27017 |
| Image version | v4.2.2 |

## 3. Upstream template problem

The original WebUI Service template always
rendered the nodePort field.

This caused an incompatible Service configuration
when selecting ClusterIP.

## 4. Implemented solution

Modified template:

5g-core/helm/free5gc/charts/free5gc-webui/templates/webui-service.yaml

The nodePort field is rendered conditionally:

    {{- if or (eq .service.type "NodePort") (eq .service.type "LoadBalancer") }}
    nodePort: {{ .service.nodePort }}
    {{- end }}

The baseline values specify:

    free5gc-webui:
      webui:
        service:
          type: ClusterIP

This avoids unnecessary external exposure
of the administrative interface.

## 5. Future administrative access

After deployment, execute on VM1:

    kubectl -n free5gc port-forward \
      svc/webui-service 5000:5000

From the Windows host, establish an SSH tunnel:

    ssh -L 5000:127.0.0.1:5000 \
      projet@192.168.56.10

Then access the WebUI in a browser:

http://localhost:5000

These commands are reserved for the deployment phase.

## 6. Resources

- CPU request: 100m
- CPU limit: 200m
- Memory request: 128Mi
- Memory limit: 256Mi

## 7. Validation results

- ClusterIP Service type: PASS.
- Correct Service port: PASS.
- No nodePort field: PASS.

WebUI configuration validation: 3/3 passed.

## 8. Remaining runtime tests

- WebUI startup.
- MongoDB connectivity.
- Administrative authentication.
- Subscriber creation.
- Subscriber configuration persistence.
- Port-forward and SSH tunnel access.

Default administrative credentials must not
be exposed outside the laboratory.
