# Auto5G Edge — Baseline Security

## 1. Security scope

The current free5GC configuration is intended for an
isolated educational laboratory.

It must not be considered a production-ready deployment.

## 2. Upstream demonstration certificates

The upstream free5GC chart includes 27 certificate
and private key files.

These files originate from:

Repository: https://github.com/free5gc/free5gc-helm
Tag: v4.2.2
Commit: 0d0b4b392bbb1b099acb9a1b37c39e0647ff6d4c

The certificate directory is preserved for laboratory
compatibility and reproducible Helm rendering.

The associated private keys are publicly known.
They must never be trusted for production security.

## 3. Kubernetes Secrets

The upstream nf-secrets.yaml template generates
14 Kubernetes Secrets from the certificate directory.

The public-certs-configmap.yaml template generates
the public certificate ConfigMap.

Kubernetes Secret values encoded in Base64 are
not encrypted by that encoding.

Rendered manifests must remain outside Git.

## 4. Git security policy

The repository ignores:

- Private key and certificate files.
- Environment variable files.
- Local credential configuration.
- Kubeconfig files.
- Private subscriber configuration.
- Secrets directories.

Exactly 27 upstream demonstration files have
explicit path-based exceptions in .gitignore.

These exceptions must never be used to store newly
generated or production private keys.

Any future modification to the demonstration files
requires renewed upstream provenance verification.

## 5. Subscriber credentials

The following must remain private:

- Subscriber authentication keys.
- OP and OPc values.
- Real subscriber authentication configuration.

Private subscriber files are stored outside version
control in the designated ignored directories.

Subscriber provisioning will occur during integration.

## 6. Network exposure

The AMF N2 Service is the only NodePort Service
in the baseline configuration.

- Protocol: SCTP
- NodePort: 31412

MongoDB and WebUI use internal ClusterIP Services.

WebUI administration will use port forwarding
and SSH tunneling.

## 7. UPF security context

The UPF requires NET_ADMIN for network configuration.

IPv4 forwarding is enabled through the permitted
net.ipv4.ip_forward sysctl.

Privilege escalation is disabled.

These permissions are required by the current
laboratory user-plane implementation.

## 8. Known limitations

- SBI communications use HTTP.
- MongoDB authentication is disabled.
- Upstream demonstration keys are publicly known.
- UDM retains upstream demonstration cryptographic data.
- Container images use version tags rather than digests.
- Network isolation has not been fully security-tested.
- Comprehensive secret scanning has not yet been performed.
- Runtime vulnerability testing has not yet been performed.

## 9. Future improvements

- Generate independent cryptographic credentials.
- Secure SBI communications.
- Enable MongoDB authentication.
- Introduce secure secret management.
- Review Kubernetes NetworkPolicies.
- Scan container images and dependencies.
- Pin verified container image digests.
- Apply least-privilege security policies.

These improvements are outside the current baseline
validation scope.
