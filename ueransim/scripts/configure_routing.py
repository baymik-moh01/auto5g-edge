#!/usr/bin/env python3

import argparse
import fcntl
import ipaddress
import tempfile
from contextlib import contextmanager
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


@contextmanager
def routing_lock(vehicle):
    with (state_file(vehicle).parent / "routing.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def save(path, commands):
    # Write-ahead journal: durable replacement in the same directory.
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".routing-")
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(commands, stream, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
        sync_directory(path.parent)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def sync_directory(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def remove(command):
    result = subprocess.run(
        ["ip", *map(str, command)], capture_output=True, text=True,
        env={**os.environ, "LC_ALL": "C"},
    )
    if result.returncode and not any(message in result.stderr for message in (
        "No such process", "No such file or directory",
        "Cannot find device", "FIB table does not exist",
    )):
        raise RuntimeError(f"Nettoyage incomplet: {result.stderr.strip()}")


def recover(path):
    commands = json.loads(path.read_text())
    while commands:
        remove(commands[-1])
        commands.pop()
        save(path, commands)
    path.unlink()
    sync_directory(path.parent)


def cleanup(vehicle):
    with routing_lock(vehicle):
        path = state_file(vehicle)
        if path.exists():
            recover(path)
            print(f"{vehicle}: routage supprime")
        else:
            print(f"{vehicle}: aucune configuration enregistree")


def may_match(rule, source):
    # Conservative: unknown selectors and inverted rules are conflicts.
    if rule.get("not") or rule.get("invert"):
        return True
    src = rule.get("src", "all")
    if src == "all":
        return True
    try:
        return ipaddress.ip_address(source) in ipaddress.ip_network(src, strict=False)
    except ValueError:
        return True


def preflight(vehicle, sessions, slices):
    rules = read_ip("-4", "rule", "show")
    for table, priority in TABLES[vehicle].values():
        for rule in rules:
            if rule.get("priority") in (priority, priority + 1):
                raise RuntimeError(f"Priorite deja utilisee: {rule['priority']}")
            if str(rule.get("table")) == str(table):
                raise RuntimeError(f"Table deja referencee: {table}")
        result = subprocess.run(
            ["ip", "-4", "route", "show", "table", str(table)],
            capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"},
        )
        if result.returncode and "FIB table does not exist" not in result.stderr:
            raise RuntimeError(result.stderr.strip())
        if result.stdout.strip():
            raise RuntimeError(f"Table deja utilisee: {table}")
    for name in slices:
        source = sessions[name]["ip"]
        _, priority = TABLES[vehicle][name]
        for rule in rules:
            if rule.get("priority", 0) >= priority:
                continue
            if (rule.get("priority") == 0 and rule.get("table") == "local"
                    and rule.get("src", "all") == "all"
                    and set(rule) <= {"priority", "src", "table", "protocol"}):
                continue
            if may_match(rule, source):
                raise RuntimeError(f"Regle prioritaire potentiellement conflictuelle: {rule}")


def configure(vehicle, mode):
    with routing_lock(vehicle):
        path = state_file(vehicle)
        if path.exists():
            raise RuntimeError(f"{vehicle}: etat existant; lancer cleanup")
        sessions = discover(vehicle, mode)
        slices = ["telemetry"] if mode == "baseline" else ["telemetry", "safety"]
        preflight(vehicle, sessions, slices)
        commands = []
        save(path, commands)
        try:
            for name in slices:
                source = sessions[name]["ip"] + "/32"
                iface = sessions[name]["interface"]
                table, priority = TABLES[vehicle][name]
                operations = [
                    ("rule", "priority", priority + 1, "from", source, "prohibit"),
                    ("route", "default", "dev", iface, "table", table),
                    ("rule", "priority", priority, "from", source, "lookup", table),
                ]
                for kind, *args in operations:
                    commands.append(["-4", kind, "del", *args])
                    save(path, commands)
                    ip("-4", kind, "add", *args)
                print(f"{vehicle} | {name} | {source} | {iface} | table {table}")
        except BaseException:
            try:
                recover(path)
            except Exception as exc:
                raise RuntimeError(f"Rollback incomplet; journal conserve: {path}: {exc}") from exc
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
