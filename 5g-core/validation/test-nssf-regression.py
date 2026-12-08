from pathlib import Path
import copy
import subprocess
import tempfile
import yaml

root = Path(__file__).resolve().parents[2]

chart = root / "5g-core/helm/free5gc"
baseline = root / "gitops/environments/baseline/values.yaml"
validator = root / "5g-core/validation/validate-baseline.py"

with baseline.open() as f:
    original = yaml.safe_load(f)

def selection(values):
    return values["free5gc-nssf"]["nssf"]["configuration"]

def disable_override(cfg):
    cfg["overrideSelection"] = False

def wrong_slice(cfg):
    cfg["nsiList"][0]["snssai"]["sd"] = "000099"

def wrong_nrf_port(cfg):
    cfg["nsiList"][0]["nsiInformationList"][0]["nrfId"] = (
        "http://nrf-nnrf:8081/nnrf-nfm/v1/nf-instances"
    )

def static_amf(cfg):
    cfg["amfSetList"][0]["amfList"] = [
        "ffa2e8d7-3275-49c7-8631-6af1df1d9d26"
    ]

def wrong_tac(cfg):
    cfg["amfSetList"][0][
        "supportedNssaiAvailabilityData"
    ][0]["tai"]["tac"] = "000099"

tests = [
    (
        "T1 - Legacy upstream configuration",
        disable_override,
        "NSSF single Telemetry NSI"
    ),
    (
        "T2 - Incorrect slice SD",
        wrong_slice,
        "NSSF single Telemetry NSI"
    ),
    (
        "T3 - Incorrect NRF port",
        wrong_nrf_port,
        "NSSF NSI identifier and NRF URI"
    ),
    (
        "T4 - Static AMF UUID",
        static_amf,
        "NSSF no static AMF instance identifiers"
    ),
    (
        "T5 - Incorrect tracking area",
        wrong_tac,
        "NSSF AMF set tracking area and slice"
    ),
]

passed = 0

with tempfile.TemporaryDirectory(
    prefix="auto5g-nssf-regression-"
) as tmp:
    tmp = Path(tmp)

    for name, mutate, expected in tests:
        print(f"\n=== {name} ===", flush=True)

        values = copy.deepcopy(original)
        mutate(selection(values))

        values_file = tmp / "values.yaml"
        rendered_file = tmp / "rendered.yaml"

        values_file.write_text(
            yaml.safe_dump(values, sort_keys=False)
        )

        with rendered_file.open("w") as output:
            subprocess.run(
                [
                    "helm", "template", "free5gc",
                    str(chart),
                    "--namespace", "free5gc",
                    "--skip-tests",
                    "-f", str(values_file)
                ],
                stdout=output,
                check=True
            )

        result = subprocess.run(
            ["python3", str(validator), str(rendered_file)],
            capture_output=True,
            text=True
        )

        output = result.stdout + result.stderr

        failures = [
            line for line in output.splitlines()
            if "[FAIL]" in line
        ]

        for line in failures:
            print(line)

        rejected = (
            result.returncode != 0
            and any(expected in line for line in failures)
        )

        if rejected:
            print("[PASS] Expected defect detected")
            passed += 1
        else:
            print("[FAIL] Expected defect not correctly detected")
            print(output)

print("\n=== REGRESSION TEST SUMMARY ===")
print(f"Passed: {passed}")
print(f"Failed: {len(tests) - passed}")
print(f"Total:  {len(tests)}")

raise SystemExit(0 if passed == len(tests) else 1)
