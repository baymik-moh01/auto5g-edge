#!/usr/bin/env python3
"""Validate V3 QoS rendering and regressions."""

from pathlib import Path
from copy import deepcopy
import subprocess
import yaml

ROOT = Path(__file__).resolve().parents[2]
CHART = ROOT / "5g-core/helm/free5gc"
ENV = ROOT / "gitops/environments"

CM = ("ConfigMap", "free5gc-free5gc-upf-upf-configmap")
DEP = ("Deployment", "free5gc-free5gc-upf-upf")
SMF = ("Deployment", "free5gc-free5gc-smf-smf")


def render(*environments):
    args = [
        "helm", "template", "free5gc", str(CHART),
        "-n", "free5gc"
    ]

    for env in environments:
        args += ["-f", str(ENV / env / "values.yaml")]

    result = subprocess.check_output(args, text=True)

    return {
        (d["kind"], d["metadata"]["name"]): d
        for d in yaml.safe_load_all(result) if d
    }


v1 = render("baseline")
v2 = render("slicing")
v3 = render("slicing", "slicing-qos")

assert v2.keys() == v3.keys()

changed = {
    key for key in v2
    if v2[key] != v3[key]
}

assert changed == {CM, DEP, SMF}, changed

print("PASS: Only expected UPF and SMF resources changed")

# Phase 10: allow only the validated SMF resource resizing.
old_smf = deepcopy(v2[SMF])
new_smf = deepcopy(v3[SMF])


def pop_smf_resources(deployment):
    containers = deployment["spec"]["template"]["spec"]["containers"]

    smf = [c for c in containers if c["name"] == "smf"]

    assert len(smf) == 1

    return smf[0].pop("resources")


old_resources = pop_smf_resources(old_smf)
new_resources = pop_smf_resources(new_smf)

assert old_resources == {
    "requests": {
        "cpu": "100m",
        "memory": "128Mi"
    },
    "limits": {
        "cpu": "200m",
        "memory": "256Mi"
    }
}

assert new_resources == {
    "requests": {
        "cpu": "250m",
        "memory": "512Mi"
    },
    "limits": {
        "cpu": "1",
        "memory": "1Gi"
    }
}

assert old_smf == new_smf

print("PASS: SMF resource sizing validated")
print("PASS: All other SMF settings preserved")

for resources, version in [(v1, "V1"), (v2, "V2")]:
    wrapper = resources[CM]["data"]["wrapper.sh"]

    assert "[QoS] V3 policy installed" not in wrapper
    assert "htb default 99" not in wrapper

    print(f"PASS: {version} has no V3 enforcement")

old_data = deepcopy(v2[CM]["data"])
new_data = deepcopy(v3[CM]["data"])

old_data.pop("wrapper.sh")
wrapper = new_data.pop("wrapper.sh")

assert old_data == new_data

print("PASS: UPF slice and DNN configuration preserved")

old_dep = deepcopy(v2[DEP])
new_dep = deepcopy(v3[DEP])

old_checksum = old_dep["spec"]["template"]["metadata"][
    "annotations"
].pop("checksum/config")

new_checksum = new_dep["spec"]["template"]["metadata"][
    "annotations"
].pop("checksum/config")

assert old_checksum != new_checksum
assert old_dep == new_dep

print("PASS: UPF rollout triggered by configuration checksum")

required = [
    "htb default 99",
    "classid 1:10 htb rate 10mbit ceil 10mbit",
    "classid 1:11 htb rate 4mbit ceil 10mbit prio 0",
    "classid 1:12 htb rate 6mbit ceil 10mbit prio 1",
    "handle 0x100/0xf00 fw flowid 1:11",
    "handle 0x200/0xf00 fw flowid 1:12",
    "-s 10.60.0.0/16",
    "-s 10.61.0.0/16",
    "parent 1:11 handle 11: fq_codel",
    "parent 1:12 handle 12: fq_codel",
]

for rule in required:
    assert rule in wrapper, rule

print("PASS: HTB classes and packet classifiers")

subprocess.run(
    ["sh", "-n"],
    input=wrapper,
    text=True,
    check=True,
)

print("PASS: UPF wrapper shell syntax")
print("ALL V3 QOS VALIDATIONS PASSED")
