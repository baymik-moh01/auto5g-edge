#!/usr/bin/env python3
"""Validate the shared experimental bottleneck for V1 and V2."""

from copy import deepcopy
from pathlib import Path
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[2]
CHART = ROOT / "5g-core/helm/free5gc"
ENV = ROOT / "gitops/environments"
APPS = ROOT / "gitops/applications"

CM = ("ConfigMap", "free5gc-free5gc-upf-upf-configmap")
DEP = ("Deployment", "free5gc-free5gc-upf-upf")


def render(*environments):
    args = [
        "helm", "template", "free5gc",
        str(CHART), "-n", "free5gc"
    ]

    for environment in environments:
        args += ["-f", str(ENV / environment / "values.yaml")]

    result = subprocess.check_output(args, text=True)

    return {
        (item["kind"], item["metadata"]["name"]): item
        for item in yaml.safe_load_all(result)
        if item
    }


for environment in ("baseline", "slicing"):
    print(f"\n=== Validating {environment} bottleneck ===")

    original = render(environment)
    experimental = render(environment, "bottleneck-only")

    assert original.keys() == experimental.keys()

    changed = {
        key for key in original
        if original[key] != experimental[key]
    }

    assert changed == {CM, DEP}, changed
    print("PASS: Only UPF resources changed")

    old_data = deepcopy(original[CM]["data"])
    new_data = deepcopy(experimental[CM]["data"])

    old_wrapper = old_data.pop("wrapper.sh")
    wrapper = new_data.pop("wrapper.sh")

    assert old_data == new_data
    assert "Shared experimental bottleneck installed" not in old_wrapper
    print("PASS: Original slice and DNN configuration preserved")

    old_dep = deepcopy(original[DEP])
    new_dep = deepcopy(experimental[DEP])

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
        "classid 1:1 htb rate 1000mbit ceil 1000mbit",
        "classid 1:10 htb rate 10mbit ceil 10mbit",
        "classid 1:99 htb rate 990mbit ceil 1000mbit",
        "parent 1:10 handle 10: fq_codel",
        "handle 0x100/0xf00 fw flowid 1:10",
        "handle 0x200/0xf00 fw flowid 1:10",
        "-s 10.60.0.0/16",
        "-s 10.61.0.0/16",
    ]

    for rule in required:
        assert rule in wrapper, rule

    for forbidden in (
        "classid 1:11",
        "classid 1:12",
        "flowid 1:11",
        "flowid 1:12",
        "prio 0",
        "prio 1 rate",
    ):
        assert forbidden not in wrapper, forbidden

    assert wrapper.count(" fq_codel") == 1

    print("PASS: Shared 10 Mbps bottleneck")
    print("PASS: Single shared queue without slice differentiation")

    subprocess.run(
        ["sh", "-n"],
        input=wrapper,
        text=True,
        check=True
    )

    print("PASS: UPF wrapper shell syntax")

    original_app = yaml.safe_load(
        (APPS / f"free5gc-{environment}.yaml").read_text()
    )

    experimental_app = yaml.safe_load(
        (APPS / f"free5gc-{environment}-bottleneck.yaml").read_text()
    )

    expected_app = deepcopy(original_app)

    expected_app["spec"]["source"]["helm"]["valueFiles"].append(
        "../../../gitops/environments/bottleneck-only/values.yaml"
    )

    assert experimental_app == expected_app

    print("PASS: GitOps application preserves original settings")

print("\nALL BOTTLENECK VALIDATIONS PASSED")
