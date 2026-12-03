import argparse
import csv
import os
import re
import subprocess
from datetime import datetime, timezone

FIELDS = ["run_id", "scenario", "git_revision", "ue_count", "slice",
          "load_mbps", "metric", "value", "unit", "timestamp_utc"]

# 1. Arguments : les conditions de l'essai
parser = argparse.ArgumentParser(description="Mesure du RTT avec ping")
parser.add_argument("--target", default="127.0.0.1")
parser.add_argument("--count", type=int, default=20)
parser.add_argument("--interval", type=float, default=0.2)
parser.add_argument("--interface", default=None,
                    help="interface de sortie, ex. uesimtun0")
parser.add_argument("--run-id", required=True)
parser.add_argument("--scenario", required=True,
                    choices=["LOCAL", "SL0", "SL1", "SL2", "SL2-NL", "SL3", "SL3-NL"])
parser.add_argument("--git-revision", default="unknown")
parser.add_argument("--ue-count", type=int, default=1)
parser.add_argument("--slice", default="baseline",
                    choices=["baseline", "safety", "telemetry"])
parser.add_argument("--load-mbps", type=float, default=0)
parser.add_argument("--output", default="results.csv")
args = parser.parse_args()

# 2. Lancer ping avec un horodatage par réponse (-D)
cmd = ["ping", "-D", "-c", str(args.count), "-i", str(args.interval)]
if args.interface:
    cmd += ["-I", args.interface]
cmd.append(args.target)
result = subprocess.run(cmd, capture_output=True, text=True,
                        env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"})

# 3. Extraire les couples (horodatage, rtt)
matches = re.findall(r"\[([\d.]+)\].*?time=([\d.]+) ms", result.stdout)

def to_utc(unix_ts):
    dt = datetime.fromtimestamp(float(unix_ts), tz=timezone.utc)
    return dt.isoformat(timespec="milliseconds").replace("+00:00", "Z")

# 4. Construire les lignes du CSV
common = {
    "run_id": args.run_id,
    "scenario": args.scenario,
    "git_revision": args.git_revision,
    "ue_count": args.ue_count,
    "slice": args.slice,
    "load_mbps": args.load_mbps,
}

rows = []
for ts, rtt in matches:
    rows.append({**common, "metric": "rtt_ms", "value": rtt,
                 "unit": "ms", "timestamp_utc": to_utc(ts)})

loss_pct = (args.count - len(matches)) / args.count * 100
now = datetime.now(timezone.utc).timestamp()
rows.append({**common, "metric": "loss_pct", "value": f"{loss_pct:.2f}",
             "unit": "%", "timestamp_utc": to_utc(now)})

# 5. Ajouter les lignes au fichier CSV
new_file = not os.path.exists(args.output)
with open(args.output, "a", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    if new_file:
        writer.writeheader()
    writer.writerows(rows)

print(f"{len(matches)}/{args.count} réponses -> {len(rows)} lignes ajoutées à {args.output}")
