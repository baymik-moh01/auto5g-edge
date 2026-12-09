"""Crée le dossier d'un essai et son run.json, avec une heure de début explicite.

Tous les outils de l'essai lisent ce fichier : mêmes conditions, même révision Git,
même heure de début (base du retrait des 30 s de chauffe).
"""
import argparse
import json
import os
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import to_iso, utc_now  # noqa: E402

SCENARIOS = ["LOCAL", "SL0", "SL1", "SL2", "SL2-NL", "SL3", "SL3-NL"]

parser = argparse.ArgumentParser(description="Préparer un essai QoS")
parser.add_argument("--results-dir", default="qos/results")
parser.add_argument("--run-id", required=True, help="ex. SL1-2UE-30M-R3")
parser.add_argument("--scenario", required=True, choices=SCENARIOS)
parser.add_argument("--git-revision", required=True, help="révision déployée par Argo CD")
parser.add_argument("--repetition", type=int, required=True)
parser.add_argument("--ue-count", type=int, required=True)
parser.add_argument("--load-mbps", type=float, default=0)
parser.add_argument("--duration", type=int, default=120, help="durée de l'essai (s)")
parser.add_argument("--warmup", type=int, default=30, help="chauffe exclue (s)")
parser.add_argument("--delay", type=int, default=20,
                    help="secondes avant le début, pour lancer tous les outils")
parser.add_argument("--notes", default="")
args = parser.parse_args()

if args.warmup >= args.duration:
    sys.exit("Erreur : la chauffe doit être plus courte que l'essai.")

run_dir = os.path.join(args.results_dir, args.run_id)
try:
    os.makedirs(run_dir)
except FileExistsError:
    sys.exit(f"Erreur : l'essai {run_dir} existe déjà (choisir un autre run-id).")

start = utc_now() + timedelta(seconds=args.delay)
run = {
    "run_id": args.run_id, "scenario": args.scenario,
    "git_revision": args.git_revision, "repetition": args.repetition,
    "ue_count": args.ue_count, "load_mbps": args.load_mbps,
    "start_utc": to_iso(start), "duration_s": args.duration,
    "warmup_s": args.warmup, "notes": args.notes,
}
with open(os.path.join(run_dir, "run.json"), "w") as f:
    json.dump(run, f, indent=2)

print(f"Essai créé : {run_dir}")
print(f"Début : {run['start_utc']}  (dans {args.delay} s) — lancer les outils maintenant.")
