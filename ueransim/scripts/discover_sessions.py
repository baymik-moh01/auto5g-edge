#!/usr/bin/env python3

import argparse
import ipaddress
import json
import subprocess
import sys


POOLS = {
    "telemetry": ipaddress.ip_network("10.61.0.0/16"),
    "safety": ipaddress.ip_network("10.60.0.0/16"),
}

PREFIXES = {
    "CAR-01": "car01tun",
    "CAR-02": "car02tun",
}


def discover(vehicle, mode):
    prefix = PREFIXES[vehicle]

    interfaces = json.loads(
        subprocess.check_output(
            ["ip", "-j", "-4", "addr", "show"],
            text=True,
        )
    )

    sessions = {}

    for iface in interfaces:
        name = iface.get("ifname")

        if not name:
            continue

        if "UP" not in iface.get("flags", []):
            continue

        if not name.startswith(prefix):
            continue

        if not name[len(prefix):].isdigit():
            continue

        for addr in iface.get("addr_info", []):
            ip = ipaddress.ip_address(addr["local"])

            for slice_name, pool in POOLS.items():
                if ip not in pool:
                    continue

                if slice_name in sessions:
                    raise RuntimeError(
                        f"{vehicle}: plusieurs sessions "
                        f"{slice_name} detectees"
                    )

                sessions[slice_name] = {
                    "interface": name,
                    "ip": str(ip),
                }

    required = (
        {"telemetry"}
        if mode == "baseline"
        else {"telemetry", "safety"}
    )

    missing = required - sessions.keys()

    if missing:
        raise RuntimeError(
            f"{vehicle}: sessions manquantes : "
            + ", ".join(sorted(missing))
        )

    telemetry = sessions["telemetry"]
    safety = (
        telemetry
        if mode == "baseline"
        else sessions["safety"]
    )

    return {
        "vehicle": vehicle,
        "mode": mode,
        "telemetry": telemetry,
        "safety": safety,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Decouverte des sessions PDU Auto5G"
    )

    parser.add_argument(
        "--vehicle",
        choices=PREFIXES,
        required=True,
    )

    parser.add_argument(
        "--mode",
        choices=["baseline", "two-slices"],
        required=True,
    )

    args = parser.parse_args()

    try:
        result = discover(args.vehicle, args.mode)
        print(json.dumps(result, indent=2))
    except (
        RuntimeError,
        subprocess.CalledProcessError,
        ValueError,
        OSError,
    ) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
