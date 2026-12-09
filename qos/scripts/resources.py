"""CPU et RAM d'UNE machine pendant un essai, une mesure par seconde.

Lancer une instance par VM (--source-vm vm1 sur le cœur, vm2 sur UERANSIM) :
chaque VM a son propre flux, jamais moyenné avec l'autre.
La colonne slice vaut "baseline" (mesure de la machine, pas d'une slice).
"""
import argparse
import os
import sys
import time
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SOURCE_VMS, Stream, load_run, to_iso, utc_now, wait_for_start  # noqa: E402


def read_cpu():
    with open("/proc/stat") as f:
        values = [int(v) for v in f.readline().split()[1:]]
    return values[3] + values[4], sum(values)      # (inactif + attente disque, total)


def read_ram_used_mib():
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            key, val = line.split(":")
            info[key] = int(val.split()[0])          # kB
    return (info["MemTotal"] - info["MemAvailable"]) / 1024


def main():
    parser = argparse.ArgumentParser(description="Mesure CPU et RAM pendant un essai")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--source-vm", required=True, choices=SOURCE_VMS)
    parser.add_argument("--interval", type=float, default=1.0)
    args = parser.parse_args()

    run = load_run(args.run_dir)
    stream = Stream(args.run_dir, run, f"monitor-host-{args.source_vm}", "baseline", {
        "tool": "proc", "protocol": "host", "role": "monitor",
        "source_vm": args.source_vm, "ue_id": "none",
    })

    start = wait_for_start(run)
    end_time = start + timedelta(seconds=run["duration_s"])
    samples, skipped = 0, 0
    try:
        idle0, total0 = read_cpu()
        while utc_now() + timedelta(seconds=args.interval) <= end_time:
            time.sleep(args.interval)
            idle1, total1 = read_cpu()
            stamp = to_iso(utc_now())
            if total1 == total0:          # compteurs figés : pas de mesure CPU valable
                stream.write("cpu_pct", None, "%", stamp)
                skipped += 1
            else:
                cpu = 100 * (1 - (idle1 - idle0) / (total1 - total0))
                stream.write("cpu_pct", f"{cpu:.1f}", "%", stamp)
            stream.write("ram_mib", f"{read_ram_used_mib():.0f}", "MiB", stamp)
            idle0, total0 = idle1, total1
            samples += 1
    except KeyboardInterrupt:
        stream.close("interrupted", "arrêt manuel", samples=samples)
        sys.exit(1)
    except OSError as e:
        stream.close("failed", f"lecture /proc impossible : {e}", samples=samples)
        sys.exit(1)

    stream.close("ok", samples=samples, cpu_missing=skipped)
    print(f"{samples} mesures CPU/RAM enregistrées ({args.source_vm})")


if __name__ == "__main__":
    main()
