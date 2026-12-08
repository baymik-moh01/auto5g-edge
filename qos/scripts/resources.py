import argparse
import csv
import os
import time
from datetime import datetime, timezone

FIELDS = ["run_id", "scenario", "git_revision", "ue_count", "slice",
          "load_mbps", "metric", "value", "unit", "timestamp_utc"]

# 1. Arguments : conditions de l'essai
parser = argparse.ArgumentParser(description="Mesure CPU et RAM de la machine pendant un essai")
parser.add_argument("--duration", type=int, default=120, help="durée en secondes")
parser.add_argument("--interval", type=float, default=1.0, help="une mesure toutes les X secondes")
parser.add_argument("--run-id", required=True)
parser.add_argument("--scenario", required=True,
                    choices=["LOCAL", "SL0", "SL1", "SL2", "SL2-NL", "SL3", "SL3-NL"])
parser.add_argument("--git-revision", default="unknown")
parser.add_argument("--ue-count", type=int, default=1)
parser.add_argument("--slice", default="baseline",
                    choices=["baseline", "safety", "telemetry"])
parser.add_argument("--load-mbps", type=float, default=0)
parser.add_argument("--output", required=True, help="ex. resources-vm1.csv")
args = parser.parse_args()

# 2. Lire les compteurs CPU du noyau
def read_cpu():
    with open("/proc/stat") as f:
        values = [int(v) for v in f.readline().split()[1:]]
    idle = values[3] + values[4]          # temps inactif + attente disque
    return idle, sum(values)

# 3. Lire la RAM utilisée
def read_ram_used_mib():
    info = {}
    with open("/proc/meminfo") as f:
        for line in f:
            key, val = line.split(":")
            info[key] = int(val.split()[0])   # valeurs en kB
    return (info["MemTotal"] - info["MemAvailable"]) / 1024

def now_utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

common = {
    "run_id": args.run_id, "scenario": args.scenario,
    "git_revision": args.git_revision, "ue_count": args.ue_count,
    "slice": args.slice, "load_mbps": args.load_mbps,
}

# 4. Boucle de mesure : on écrit chaque mesure tout de suite
new_file = not os.path.exists(args.output)
samples = int(args.duration / args.interval)
with open(args.output, "a", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    if new_file:
        writer.writeheader()

    idle0, total0 = read_cpu()
    for i in range(samples):
        time.sleep(args.interval)
        idle1, total1 = read_cpu()
        cpu_pct = 100 * (1 - (idle1 - idle0) / (total1 - total0))
        idle0, total0 = idle1, total1
        ram = read_ram_used_mib()
        ts = now_utc()
        writer.writerow({**common, "metric": "cpu_pct", "value": f"{cpu_pct:.1f}",
                         "unit": "%", "timestamp_utc": ts})
        writer.writerow({**common, "metric": "ram_mib", "value": f"{ram:.0f}",
                         "unit": "MiB", "timestamp_utc": ts})
        f.flush()
        print(f"[{i + 1}/{samples}] CPU = {cpu_pct:5.1f} %   RAM = {ram:6.0f} MiB")
