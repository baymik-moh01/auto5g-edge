# MongoDB — Persistent Database

## 1. Objective

Provide persistent database storage for the
free5GC network functions.

MongoDB stores subscriber information and
other network function data.

## 2. Configuration

| Parameter | Value |
|---|---|
| Workload | StatefulSet |
| Replicas | 1 |
| MongoDB version | 7.0.9 |
| Database name | free5gc |
| Service | mongodb |
| Port | 27017 |
| Service type | ClusterIP |
| StorageClass | local-path |
| Storage size | 6Gi |
| Access mode | ReadWriteOnce |

Container image:

docker.io/bitnamilegacy/mongodb:7.0.9-debian-12-r4

Database URI:

mongodb://mongodb:27017

## 3. Persistent storage

K3s provides dynamic storage provisioning
through the local-path StorageClass.

The MongoDB StatefulSet uses a volumeClaimTemplate
to request persistent storage.

The PVC is created when the StatefulSet is deployed.

## 4. Upstream storage problem

The original MongoDB chart defines an additional
static PersistentVolume:

- Name: free5gc-pv-mongo
- StorageClass: microk8s-hostpath
- Capacity: 8Gi
- Path: /home/free5gc/mongo
- Required node hostname: free5gc

This configuration does not match the Auto5G Edge
K3s infrastructure.

## 5. Implemented solution

The static PersistentVolume was disabled through
the environment-specific Helm values:

    mongodb:
      extraDeploy: []
      persistence:
        enabled: true
        size: 6Gi
        storageClass: local-path

The upstream MongoDB templates remain unchanged.

The extraDeploy override prevents generation
of the incompatible static PersistentVolume.

## 6. Resource allocation

| Resource | Request | Limit |
|---|---|---|
| CPU | 500m | 750m |
| Memory | 512Mi | 768Mi |
| Ephemeral storage | 50Mi | 1024Mi |

## 7. Security limitations

MongoDB authentication is disabled in Baseline V1.

The database is exposed through an internal
Kubernetes Service only.

This configuration is intended for an isolated lab
and is not production-ready.

## 8. Validation results

- StatefulSet rendering: PASS.
- PVC template configuration: PASS.
- StorageClass consistency: PASS.
- Storage capacity: PASS.
- Static PersistentVolume removal: PASS.
- Kubernetes API validation: PASS.

## 9. Remaining runtime tests

- MongoDB startup.
- Dynamic PVC and PV provisioning.
- Database connectivity.
- Data persistence after Pod recreation.
- Database access from network functions.

Local-path storage does not provide high
availability across Kubernetes nodes.

The StorageClass uses a Delete reclaim policy,
so PVC deletion may result in data loss.
