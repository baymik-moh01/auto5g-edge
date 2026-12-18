#!/usr/bin/env python3
"""Validate rendered V1 and V2 network slicing configurations."""

from pathlib import Path
import subprocess
import yaml


ROOT = Path(__file__).resolve().parents[2]
CHART = ROOT / "5g-core/helm/free5gc"

TELEMETRY = (1, "000001")
SAFETY = (2, "000002")


def snssai(value):
    return value["sst"], str(value["sd"])


def render(environment):
    values = (
        ROOT / "gitops/environments"
        / environment / "values.yaml"
    )

    result = subprocess.check_output(
        [
            "helm", "template", "free5gc", str(CHART),
            "--namespace", "free5gc",
            "-f", str(values),
        ],
        text=True,
    )

    return [
        item["data"]
        for item in yaml.safe_load_all(result)
        if item and item.get("kind") == "ConfigMap"
        and "data" in item
    ]


def get_config(configmaps, filename):
    matches = [
        cm for cm in configmaps
        if filename in cm
    ]
    assert len(matches) == 1, filename
    return yaml.safe_load(matches[0][filename])


def validate(environment, expected):
    print(f"\n=== Validating {environment} ===")

    cms = render(environment)
    slices = set(expected)
    dnns = {item[0] for item in expected.values()}
    pools = {item[1] for item in expected.values()}

    # AMF
    amf = get_config(cms, "amfcfg.yaml")["configuration"]

    assert {
        snssai(s)
        for p in amf["plmnSupportList"]
        for s in p["snssaiList"]
    } == slices

    assert set(amf["supportDnnList"]) == dnns
    print("PASS: AMF slice and DNN support")

    # SMF
    smf = get_config(cms, "smfcfg.yaml")["configuration"]

    assert {
        snssai(item["sNssai"]): {
            d["dnn"] for d in item["dnnInfos"]
        }
        for item in smf["snssaiInfos"]
    } == {
        key: {value[0]}
        for key, value in expected.items()
    }

    nodes = smf["userplaneInformation"]["upNodes"]

    upfs = [
        value for value in nodes.values()
        if value["type"] == "UPF"
    ]

    assert len(upfs) == 1
    upf_node = upfs[0]

    assert {
        snssai(item["sNssai"]): {
            (dnn["dnn"], pool["cidr"])
            for dnn in item["dnnUpfInfoList"]
            for pool in dnn["pools"]
        }
        for item in upf_node["sNssaiUpfInfos"]
    } == {
        key: {value}
        for key, value in expected.items()
    }

    assert {
        dnn
        for interface in upf_node["interfaces"]
        if interface["interfaceType"] == "N3"
        for dnn in interface["networkInstances"]
    } == dnns

    print("PASS: SMF slice, DNN and address pool mapping")
    print("PASS: Single UPF and N3 network instances")

    # NSSF
    nssf = get_config(cms, "nssfcfg.yaml")["configuration"]

    assert {
        snssai(item["snssai"])
        for item in nssf["nsiList"]
    } == slices

    assert {
        snssai(s)
        for p in nssf["supportedNssaiInPlmnList"]
        for s in p["supportedSnssaiList"]
    } == slices

    assert {
        snssai(s)
        for ta in nssf["taList"]
        for s in ta["supportedSnssaiList"]
    } == slices

    assert {
        snssai(s)
        for amf_set in nssf["amfSetList"]
        for tai in amf_set["supportedNssaiAvailabilityData"]
        for s in tai["supportedSnssaiList"]
    } == slices

    print("PASS: NSSF selection and slice availability")

    # UPF
    upf = get_config(cms, "upfcfg.yaml")

    assert {
        (d["dnn"], d["cidr"])
        for d in upf["dnnList"]
    } == set(expected.values())

    print("PASS: UPF DNN and subnet mapping")

    # NAT rules
    wrapper = next(
        cm["wrapper.sh"] for cm in cms
        if "upfcfg.yaml" in cm
    )

    subprocess.run(
        ["sh", "-n"],
        input=wrapper,
        text=True,
        check=True,
    )

    nat_rules = [
        line.strip()
        for line in wrapper.splitlines()
        if "POSTROUTING" in line
        and "MASQUERADE" in line
    ]

    assert set(nat_rules) == {
        f"iptables -t nat -A POSTROUTING "
        f"-s {pool} -o eth0 -j MASQUERADE"
        for pool in pools
    }
    assert len(nat_rules) == len(pools)

    print("PASS: UPF NAT rules and wrapper syntax")


if __name__ == "__main__":
    telemetry = ("auto5g-telemetry", "10.61.0.0/16")
    safety = ("auto5g-safety", "10.60.0.0/16")

    validate("baseline", {
        TELEMETRY: telemetry,
    })

    validate("slicing", {
        TELEMETRY: telemetry,
        SAFETY: safety,
    })

    print("\nALL SLICING VALIDATIONS PASSED")
