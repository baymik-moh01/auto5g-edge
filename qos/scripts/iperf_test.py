import argparse
import csv
import json
import os
import subprocess
from datetime import datetime, timezone

FIELDS = ["run_id", "scenario", "git_revision", "ue_count", "slice",
          "load_mbps", "metric", "value", "unit", "timestamp_utc"]

# 1. Arguments : conditions de l'essai
parser = argparse.ArgumentParser(description="Mesure débit / gigue / pertes avec iPerf3")
parser.add_argument("--server", default="127.0.0.1")
parser.add_argument("--port", type=int, default=5201,
                    help="port du serveur iPerf3 (un port par flux simultané)")
parser.add_argument("--bind", default=None,
                    help="adresse IP source de l'UE, ex. 10.60.0.1")
parser.add_argument("--mode", required=True, choices=["tcp", "udp"])
parser.add_argument("--bitrate", default="10M", help="débit UDP envoyé, ex. 10M")
parser.add_argument("--duration", type=int, default=10)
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

# 2. Lancer iPerf3 en mode JSON (-J)
cmd = ["iperf3", "-c", args.server, "-p", str(args.port), "-t", str(args.duration), "-J"]
if args.mode == "udp":
    cmd += ["-u", "-b", args.bitrate]
if args.bind:
    cmd += ["-B", args.bind]
result = subprocess.run(cmd, capture_output=True, text=True)
data = json.loads(result.stdout)

now = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
common = {
    "run_id": args.run_id, "scenario": args.scenario,
    "git_revision": args.git_revision, "ue_count": args.ue_count,
    "slice": args.slice, "load_mbps": args.load_mbps, "timestamp_utc": now,
}

# 3. Lire les résultats côté récepteur
units = {"throughput_mbps": "Mbit/s", "jitter_ms": "ms", "loss_pct": "%"}
metrics = ["throughput_mbps"]
if args.mode == "udp":
    metrics += ["jitter_ms", "loss_pct"]

values = {}
if "error" in data:
    print("Erreur iPerf3 :", data["error"])
else:
    end = data["end"]
    received = end.get("sum_received", end.get("sum"))
    values["throughput_mbps"] = f"{received['bits_per_second'] / 1e6:.3f}"
    if args.mode == "udp":
        values["jitter_ms"] = f"{received['jitter_ms']:.3f}"
        values["loss_pct"] = f"{received['lost_percent']:.2f}"

rows = []
for m in metrics:
    rows.append({**common, "metric": m, "value": values.get(m, ""), "unit": units[m]})

# 4. Ajouter au CSV
new_file = not os.path.exists(args.output)
with open(args.output, "a", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    if new_file:
        writer.writeheader()
    writer.writerows(rows)

for r in rows:
    print(f"{r['metric']:16} = {r['value'] or 'MANQUANT'} {r['unit']}")
