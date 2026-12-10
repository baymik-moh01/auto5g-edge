#!/usr/bin/env python3

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from discover_sessions import discover


TABLES = {
    "CAR-01": {
        "telemetry": (2001, 200),
        "safety": (2002, 202),
    },
    "CAR-02": {
        "telemetry": (2003, 204),
        "safety": (2004, 206),
    },
}


def ip(*args):
    subprocess.run(["ip", *map(str, args)], check=True)


def read_ip(*args):
    return json.loads(
        subprocess.check_output(
            ["ip", "-j", *map(str, args)],
            text=True,
        )
    )


def state_file(vehicle):
    namespace = os.stat("/proc/self/ns/net").st_ino
    directory = Path("/run/auto5g") / str(namespace)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    return directory / f"{vehicle.lower()}-routing.json"


def cleanup(vehicle):
    os.environ["LC_ALL"] = "C"
    path = state_file(vehicle)

    if not path.exists():
        print(f"{vehicle}: aucune configuration enregistree")
        return

    commands = json.loads(path.read_text())

    for command in reversed(commands):
        result = subprocess.run(
            ["ip", *map(str, command)],
            capture_output=True,
            text=True,
        )

        if result.returncode != 0:
            error = result.stderr.strip()

            missing = any(message in error for message in (
                "No such process",
                "No such file or directory",
                "Cannot find device",
                "FIB table does not exist",
            ))

            if not missing:
                print(
                    f"Nettoyage incomplet : {error}",
                    file=sys.stderr,
                )
                raise RuntimeError(
                    "Fichier d'etat conserve pour diagnostic"
                )

        commands.pop()
        path.write_text(json.dumps(commands, indent=2))

    path.unlink()
    print(f"{vehicle}: routage supprime")


def configure(vehicle, mode):
    path = state_file(vehicle)

    if path.exists():
        raise RuntimeError(
            f"{vehicle}: configuration deja enregistree"
        )

    sessions = discover(vehicle, mode)

    slices = (
        ["telemetry"]
        if mode == "baseline"
        else ["telemetry", "safety"]
    )

    # Refuser les conflits avant toute modification.
    rules = read_ip("-4", "rule", "show")

    for table, priority in TABLES[vehicle].values():
        for rule in rules:
            if rule.get("priority") in (priority, priority + 1):
                raise RuntimeError(
                    f"Priorite deja utilisee : {rule['priority']}"
                )

        routes = subprocess.run(
            ["ip", "-4", "route", "show", "table", str(table)],
            capture_output=True,
            text=True,
        )

        if routes.stdout.strip():
            raise RuntimeError(f"Table deja utilisee : {table}")

    installed = []

    try:
        for slice_name in slices:
            session = sessions[slice_name]
            source = session["ip"] + "/32"
            iface = session["interface"]

            table, priority = TABLES[vehicle][slice_name]

            # Installer la protection avant la route.
            ip("-4", "rule", "add",
               "priority", priority + 1,
               "from", source, "prohibit")

            installed.append((
                "-4", "rule", "del",
                "priority", priority + 1,
                "from", source, "prohibit"
            ))

            ip("-4", "route", "add",
               "default", "dev", iface,
               "table", table)

            installed.append((
                "-4", "route", "del",
                "default", "dev", iface,
                "table", table
            ))

            ip("-4", "rule", "add",
               "priority", priority,
               "from", source, "lookup", table)

            installed.append((
                "-4", "rule", "del",
                "priority", priority,
                "from", source, "lookup", table
            ))

            print(
                f"{vehicle} | {slice_name} | "
                f"{source} | {iface} | table {table}"
            )

        path.write_text(json.dumps(installed, indent=2))

    except Exception:
        for command in reversed(installed):
            subprocess.run(
                ["ip", *map(str, command)],
                check=False,
            )
        raise


def main():
    parser = argparse.ArgumentParser(
        description="Configuration du routage Auto5G"
    )

    parser.add_argument(
        "action",
        choices=["configure", "cleanup"],
    )

    parser.add_argument(
        "--vehicle",
        choices=TABLES,
        required=True,
    )

    parser.add_argument(
        "--mode",
        choices=["baseline", "two-slices"],
    )

    args = parser.parse_args()

    if os.geteuid() != 0:
        parser.error("Execution avec sudo requise")

    if args.action == "configure" and not args.mode:
        parser.error("--mode est obligatoire pour configure")

    try:
        if args.action == "configure":
            configure(args.vehicle, args.mode)
        else:
            cleanup(args.vehicle)

    except (
        RuntimeError,
        subprocess.CalledProcessError,
        OSError,
        ValueError,
    ) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
