#!/usr/bin/env python3

import argparse
import ipaddress
import json
import subprocess
import sys
from urllib.parse import urlparse

from discover_sessions import discover
from configure_routing import TABLES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vehicle", choices=TABLES, required=True)
    parser.add_argument(
        "--mode",
        choices=["baseline", "two-slices"],
        required=True,
    )
    parser.add_argument("--edge-url", required=True)
    args = parser.parse_args()

    try:
        destination = str(ipaddress.IPv4Address(
            urlparse(args.edge_url).hostname
        ))

        sessions = discover(args.vehicle, args.mode)

        slices = (
            ["telemetry"]
            if args.mode == "baseline"
            else ["telemetry", "safety"]
        )

        for name in slices:
            session = sessions[name]
            table, _ = TABLES[args.vehicle][name]

            routes = json.loads(subprocess.check_output(
                [
                    "ip", "-j", "-4", "route", "get",
                    destination, "from", session["ip"],
                ],
                text=True,
            ))

            route = routes[0]

            if (
                route.get("dev") != session["interface"]
                or str(route.get("table")) != str(table)
            ):
                raise RuntimeError(
                    f"{args.vehicle}: chemin {name} incorrect : {route}"
                )

            print(
                f"OK | {args.vehicle} | {name} | "
                f"{session['ip']} -> {destination} | "
                f"{session['interface']} | table {table}"
            )

    except (ValueError, RuntimeError, OSError,
            subprocess.CalledProcessError, IndexError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
