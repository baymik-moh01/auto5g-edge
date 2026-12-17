"""Outils communs aux scripts de mesure QoS.

Chaque essai a un dossier (qos/results/<run_id>/) qui contient :
  - run.json : les conditions de l'essai, écrites UNE fois par start_run.py
               (scénario, révision Git, nombre d'UE, charge, heure de début...)
  - un fichier CSV par flux de mesure, au format exact du contrat
  - un fichier <flux>.meta.json par flux : protocole, rôle, VM, UE, statut, erreurs
Le format CSV du contrat n'est pas modifié : l'identité du flux est dans le .meta.json.
"""
import csv
import json
import os
import time
from datetime import datetime, timezone

FIELDS = ["run_id", "scenario", "git_revision", "ue_count", "slice",
          "load_mbps", "metric", "value", "unit", "timestamp_utc"]
SLICES = ["baseline", "safety", "telemetry"]
SOURCE_VMS = ["vm1", "vm2", "local"]


def utc_now():
    return datetime.now(timezone.utc)


def to_iso(dt):
    return dt.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_iso(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def load_run(run_dir):
    """Lit run.json : c'est la seule source des conditions de l'essai."""
    with open(os.path.join(run_dir, "run.json")) as f:
        return json.load(f)


def wait_for_start(run):
    """Attend l'heure de début commune à tous les outils de l'essai."""
    start = parse_iso(run["start_utc"])
    delay = (start - utc_now()).total_seconds()
    if delay > 0:
        print(f"Attente du début de l'essai : {delay:.1f} s")
        time.sleep(delay)
    return start


class Stream:
    """Un flux de mesure : un CSV (format du contrat) + un fichier de métadonnées.

    Le CSV est ouvert en mode 'x' : il ne peut pas écraser un flux existant.
    """

    def __init__(self, run_dir, run, stream_id, slice_, meta):
        self.csv_path = os.path.join(run_dir, f"{stream_id}.csv")
        self.meta_path = os.path.join(run_dir, f"{stream_id}.meta.json")
        self.common = {
            "run_id": run["run_id"], "scenario": run["scenario"],
            "git_revision": run["git_revision"], "ue_count": run["ue_count"],
            "slice": slice_, "load_mbps": run["load_mbps"],
        }
        self.meta = {"stream_id": stream_id, "run_id": run["run_id"],
                     "slice": slice_, "status": "running", "error": None,
                     "started_at": to_iso(utc_now()), **meta}
        self.file = open(self.csv_path, "x", newline="")
        self.writer = csv.DictWriter(self.file, fieldnames=FIELDS)
        self.writer.writeheader()
        self._save_meta()

    def write(self, metric, value, unit, timestamp):
        """value=None => mesure manquante : case vide, jamais 0."""
        text = "" if value is None else value
        self.writer.writerow({**self.common, "metric": metric, "value": text,
                              "unit": unit, "timestamp_utc": timestamp})
        self.file.flush()

    def close(self, status, error=None, **extra):
        self.file.close()
        self.meta.update(status=status, error=error,
                         ended_at=to_iso(utc_now()), **extra)
        self._save_meta()

    def _save_meta(self):
        with open(self.meta_path, "w") as f:
            json.dump(self.meta, f, indent=2)
