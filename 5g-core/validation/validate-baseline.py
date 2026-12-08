#!/usr/bin/env python3

"""Static validation of the Auto5G Edge V1 baseline."""

import sys
import base64
from pathlib import Path
from collections import Counter

import yaml


EXPECTED_COUNTS = {
    "ConfigMap": 13,
    "Deployment": 11,
    "NetworkPolicy": 1,
    "PodDisruptionBudget": 1,
    "Secret": 14,
    "Service": 15,
    "ServiceAccount": 1,
    "StatefulSet": 1,
}

PLMN = {"mcc": "001", "mnc": "01"}
SLICE = {"sst": 1, "sd": "000001"}
DNN = "auto5g-telemetry"
UE_POOL = "10.61.0.0/16"

passed = 0
failed = 0


def check(name, condition):
    global passed, failed

    if condition:
        passed += 1
        print(f"[PASS] {name}")
    else:
        failed += 1
        print(f"[FAIL] {name}")


def main():
    if len(sys.argv) != 2:
        print("Usage: validate-baseline.py <rendered.yaml>")
        return 1

    path = Path(sys.argv[1])

    docs = [
        d for d in yaml.safe_load_all(path.read_text())
        if d
    ]

    resources = {
        (d["kind"], d["metadata"]["name"]): d
        for d in docs
    }

    def resource(kind, name):
        return resources[(kind, name)]

    def config(name, key):
        cm = resource("ConfigMap", name)
        return yaml.safe_load(cm["data"][key])

    print("=== AUTO5G EDGE BASELINE VALIDATION ===")

    counts = Counter(d["kind"] for d in docs)

    check("Total resources: 57", len(docs) == 57)
    check("Expected resource inventory",
          counts == EXPECTED_COUNTS)
    check("Unique resource identities",
          len(resources) == len(docs))
    check("No standalone test Pods",
          counts["Pod"] == 0)
    check("No static PersistentVolumes",
          counts["PersistentVolume"] == 0)

    print("\n=== MONGODB ===")

    mongo = resource("StatefulSet", "mongodb")
    claim = mongo["spec"]["volumeClaimTemplates"][0]["spec"]

    check("MongoDB single replica",
          mongo["spec"]["replicas"] == 1)

    check("MongoDB local-path StorageClass",
          claim["storageClassName"] == "local-path")

    check("MongoDB storage capacity: 6Gi",
          claim["resources"]["requests"]["storage"] == "6Gi")

    check("MongoDB ReadWriteOnce storage",
          "ReadWriteOnce" in claim["accessModes"])

    print("\n=== KUBERNETES SERVICES ===")

    amf = resource(
        "Service",
        "free5gc-free5gc-amf-amf-n2"
    )

    check("AMF N2 NodePort Service",
          amf["spec"]["type"] == "NodePort")

    check("AMF SCTP port configuration",
          any(
              p.get("protocol") == "SCTP"
              and p["port"] == 38412
              and p.get("nodePort") == 31412
              for p in amf["spec"]["ports"]
          ))

    upf = resource(
        "Service",
        "free5gc-free5gc-upf-upf-service"
    )

    check("UPF headless Service",
          upf["spec"].get("clusterIP") == "None")

    check("UPF PFCP UDP port 8805",
          any(
              p["port"] == 8805
              and p.get("protocol") == "UDP"
              for p in upf["spec"]["ports"]
          ))

    webui = resource("Service", "webui-service")

    check("WebUI ClusterIP",
          webui["spec"]["type"] == "ClusterIP")

    check("WebUI port 5000",
          any(p["port"] == 5000
              for p in webui["spec"]["ports"]))

    check("WebUI has no NodePort",
          all("nodePort" not in p
              for p in webui["spec"]["ports"]))

    nodeports = [
        d["metadata"]["name"]
        for d in docs
        if d["kind"] == "Service"
        and d["spec"].get("type") == "NodePort"
    ]

    check("Only AMF N2 uses NodePort",
          nodeports == ["free5gc-free5gc-amf-amf-n2"])

    print("\n=== NETWORK CONFIGURATION ===")

    amfcfg = config(
        "free5gc-free5gc-amf-configmap",
        "amfcfg.yaml"
    )["configuration"]

    check("AMF supported PLMN",
          all(x["plmnId"] == PLMN
              for x in amfcfg["plmnSupportList"])
          and bool(amfcfg["plmnSupportList"]))

    check("AMF tracking area",
          any(
              x["plmnId"] == PLMN
              and x["tac"] == "000001"
              for x in amfcfg["supportTaiList"]
          ))

    check("AMF single supported slice",
          all(
              x["snssaiList"] == [SLICE]
              for x in amfcfg["plmnSupportList"]
          ))

    smfcfg = config(
        "free5gc-free5gc-smf-configmap",
        "smfcfg.yaml"
    )["configuration"]

    topology = smfcfg["userplaneInformation"]
    nodes = topology["upNodes"]

    check("SMF single-UPF topology",
          set(nodes) == {"gNB1", "UPF"}
          and nodes["gNB1"]["type"] == "AN"
          and nodes["UPF"]["type"] == "UPF")

    check("SMF gNB-to-UPF link",
          topology["links"] == [
              {"A": "gNB1", "B": "UPF"}
          ])

    slices = nodes["UPF"]["sNssaiUpfInfos"]

    check("SMF UPF slice consistency",
          len(slices) == 1
          and slices[0]["sNssai"] == SLICE)

    dnns = slices[0]["dnnUpfInfoList"]

    check("SMF UPF DNN consistency",
          len(dnns) == 1
          and dnns[0]["dnn"] == DNN)

    check("SMF UE address pool",
          any(
              pool["cidr"] == UE_POOL
              for pool in dnns[0]["pools"]
          ))

    upfcfg = config(
        "free5gc-free5gc-upf-upf-configmap",
        "upfcfg.yaml"
    )

    check("UPF gtp5g forwarder",
          upfcfg["gtpu"]["forwarder"] == "gtp5g")

    check("UPF DNN and UE address pool",
          len(upfcfg["dnnList"]) == 1
          and upfcfg["dnnList"][0]["dnn"] == DNN
          and upfcfg["dnnList"][0]["cidr"] == UE_POOL)

    nrfcfg = config(
        "free5gc-free5gc-nrf-configmap",
        "nrfcfg.yaml"
    )["configuration"]

    check("NRF PLMN",
          nrfcfg["DefaultPlmnId"] == PLMN)

    ausfcfg = config(
        "free5gc-free5gc-ausf-configmap",
        "ausfcfg.yaml"
    )["configuration"]

    check("AUSF PLMN",
          ausfcfg["plmnSupportList"] == [PLMN])

    nssfcfg = config(
        "free5gc-free5gc-nssf-configmap",
        "nssfcfg.yaml"
    )["configuration"]

    check("NSSF supported PLMN",
          nssfcfg["supportedPlmnList"] == [PLMN])

    check("NSSF supported slice",
          nssfcfg["supportedNssaiInPlmnList"] == [
              {
                  "plmnId": PLMN,
                  "supportedSnssaiList": [SLICE]
              }
          ])

    expected_nrf_uri = (
        "http://nrf-nnrf:8000/nnrf-nfm/v1/nf-instances"
    )

    expected_tai = {
        "plmnId": PLMN,
        "tac": "000001"
    }

    nsi_list = nssfcfg.get("nsiList", [])

    check("NSSF single Telemetry NSI",
          len(nsi_list) == 1
          and nsi_list[0].get("snssai") == SLICE)

    check("NSSF NSI identifier and NRF URI",
          len(nsi_list) == 1
          and nsi_list[0].get("nsiInformationList") == [
              {
                  "nrfId": expected_nrf_uri,
                  "nsiId": 11
              }
          ])

    amf_sets = nssfcfg.get("amfSetList", [])

    check("NSSF single AMF set",
          len(amf_sets) == 1
          and amf_sets[0].get("amfSetId") == "3f8")

    check("NSSF AMF set NRF URI",
          len(amf_sets) == 1
          and amf_sets[0].get("nrfAmfSet") == expected_nrf_uri)

    check("NSSF no static AMF instance identifiers",
          nssfcfg.get("amfList") == []
          and len(amf_sets) == 1
          and amf_sets[0].get("amfList") == [])

    check("NSSF AMF set tracking area and slice",
          len(amf_sets) == 1
          and amf_sets[0].get(
              "supportedNssaiAvailabilityData"
          ) == [
              {
                  "tai": expected_tai,
                  "supportedSnssaiList": [SLICE]
              }
          ])

    check("NSSF baseline tracking area",
          nssfcfg.get("taList") == [
              {
                  "tai": expected_tai,
                  "accessType": "3GPP_ACCESS",
                  "supportedSnssaiList": [SLICE]
              }
          ])

    check("NSSF no roaming slice mappings",
          nssfcfg.get("mappingListFromPlmn") == [])

    print("\n=== CONTAINER IMAGES ===")

    workloads = [
        d for d in docs
        if d["kind"] in ("Deployment", "StatefulSet")
    ]

    images = []

    for workload in workloads:
        spec = workload["spec"]["template"]["spec"]

        for container in (
            spec.get("containers", [])
            + spec.get("initContainers", [])
        ):
            images.append(container["image"])

    check("All container images explicitly versioned",
          bool(images) and all(
              "@" in image
              or (
                  ":" in image.rsplit("/", 1)[-1]
                  and not image.endswith(":latest")
              )
              for image in images
          ))

    print("\n=== CERTIFICATE FIXTURES ===")

    cert_dir = (
        Path(__file__).resolve().parents[1]
        / "helm" / "free5gc" / "cert"
    )

    certs = sorted(cert_dir.glob("*.pem"))

    check("Expected 14 certificate files",
          len(certs) == 14)

    check("Expected 13 private key fixtures",
          len(list(cert_dir.glob("*.key"))) == 13)

    for cert in certs:
        nf = cert.stem

        secret = resource(
            "Secret",
            f"free5gc-{nf}-tls-secret"
        )

        data = secret["data"]

        cert_match = (
            base64.b64decode(data[f"{nf}.pem"], validate=True)
            == cert.read_bytes()
        )

        key_file = cert_dir / f"{nf}.key"

        expected_key = (
            key_file.read_bytes()
            if key_file.exists()
            else b""
        )

        key_match = (
            base64.b64decode(data[f"{nf}.key"], validate=True)
            == expected_key
        )

        check(f"{nf} certificate fixture consistency",
              cert_match and key_match
              and (key_file.exists() or nf == "af"))

    print("\n=== FINAL SUMMARY ===")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total:  {passed + failed}")

    if failed:
        print("BASELINE VALIDATION FAILED")
        return 1

    print("BASELINE VALIDATION PASSED")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, TypeError, ValueError, OSError,
            IndexError, yaml.YAMLError) as exc:
        print(f"[FAIL] Validation could not complete: {exc}")
        sys.exit(1)
