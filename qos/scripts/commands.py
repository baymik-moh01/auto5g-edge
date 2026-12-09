"""Délais des commandes Edge, à partir des horodatages du SERVEUR Edge.

Interroge GET /events pendant l'essai, puis pendant --grace secondes de plus pour
laisser les commandes en cours atteindre leur échéance (contrat : 15 s).
À lancer sur la même machine que l'Edge (VM1) : la fenêtre de mesure est alors
comparée à des horodatages de la même horloge.

Produit :
  - commands.csv : une ligne par commande (format du contrat) ;
  - commands-edge.csv : métriques command_ack_ms / command_complete_ms (format du contrat).
Seules les commandes créées dans la fenêtre [début + chauffe, fin] sont retenues.
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SOURCE_VMS, Stream, load_run, parse_iso, to_iso, utc_now, wait_for_start  # noqa: E402

COMMAND_FIELDS = ["run_id", "command_id", "vehicle_id", "created_at",
                  "received_ack_at", "completed_ack_at", "status"]


def fetch_events(edge_url, timeout=2):
    with urllib.request.urlopen(f"{edge_url.rstrip('/')}/events", timeout=timeout) as r:
        data = json.load(r)
    return data["events"]


def build_commands(events, window_start, window_end):
    """Regroupe les événements par commande. Renvoie une liste de dictionnaires."""
    commands = {}
    for ev in sorted(events, key=lambda e: e["timestamp"]):
        cid = ev.get("command_id")
        if not cid:
            continue
        c = commands.setdefault(cid, {"command_id": cid, "vehicle_id": ev.get("vehicle_id"),
                                      "created_at": None, "received_ack_at": None,
                                      "completed_ack_at": None, "failed": False})
        kind = ev["type"]
        if kind == "COMMAND_CREATED" and c["created_at"] is None:
            c["created_at"] = ev["timestamp"]
        elif kind == "COMMAND_RECEIVED" and c["received_ack_at"] is None:
            c["received_ack_at"] = ev["timestamp"]
        elif kind == "COMMAND_COMPLETED" and c["completed_ack_at"] is None:
            c["completed_ack_at"] = ev["timestamp"]
        elif kind == "COMMAND_FAILED":
            c["failed"] = True

    kept = []
    for c in commands.values():
        if c["created_at"] is None:
            continue                       # création hors de notre observation
        created = parse_iso(c["created_at"])
        if not (window_start <= created < window_end):
            continue
        if c["completed_ack_at"]:
            c["status"] = "COMPLETED"
        elif c["failed"]:
            c["status"] = "FAILED"
        elif c["received_ack_at"]:
            c["status"] = "RECEIVED"
        else:
            c["status"] = "NO_ACK"
        kept.append(c)
    return kept


def delay_ms(start_text, end_text):
    if not end_text:
        return None
    return f"{(parse_iso(end_text) - parse_iso(start_text)).total_seconds() * 1000:.1f}"


def main():
    parser = argparse.ArgumentParser(description="Délais des commandes Edge")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--edge-url", default=os.environ.get("EDGE_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--source-vm", required=True, choices=SOURCE_VMS)
    parser.add_argument("--poll", type=float, default=1.0, help="intervalle entre deux lectures")
    parser.add_argument("--grace", type=int, default=15, help="attente après la fin (s)")
    args = parser.parse_args()

    run = load_run(args.run_dir)
    stream = Stream(args.run_dir, run, "commands-edge", "safety", {
        "tool": "edge-events", "protocol": "http", "role": "commands",
        "source_vm": args.source_vm, "ue_id": "none", "edge_url": args.edge_url,
    })

    start = wait_for_start(run)
    window_start = start + timedelta(seconds=run["warmup_s"])
    window_end = start + timedelta(seconds=run["duration_s"])
    stop = window_end + timedelta(seconds=args.grace)

    events, polls_ok, polls_failed, last_error = {}, 0, 0, None
    while utc_now() < stop:
        try:
            for ev in fetch_events(args.edge_url):
                events[ev["event_id"]] = ev          # dédoublonnage par event_id
            polls_ok += 1
        except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
            polls_failed += 1
            last_error = str(e)
        time.sleep(args.poll)

    if polls_ok == 0:
        stream.write("command_ack_ms", None, "ms", to_iso(utc_now()))
        stream.close("failed", f"API Edge injoignable : {last_error}", polls_failed=polls_failed)
        print("ÉCHEC : aucune lecture de /events n'a réussi")
        sys.exit(1)

    commands = build_commands(events.values(), window_start, window_end)
    with open(os.path.join(args.run_dir, "commands.csv"), "x", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COMMAND_FIELDS)
        writer.writeheader()
        for c in commands:
            writer.writerow({"run_id": run["run_id"], **{k: c[k] or "" for k in COMMAND_FIELDS[1:]}})

    for c in commands:
        stream.write("command_ack_ms", delay_ms(c["created_at"], c["received_ack_at"]),
                     "ms", c["created_at"])
        stream.write("command_complete_ms", delay_ms(c["created_at"], c["completed_ack_at"]),
                     "ms", c["created_at"])
    stream.close("ok", commands=len(commands), polls_ok=polls_ok, polls_failed=polls_failed,
                 last_poll_error=last_error)
    print(f"{len(commands)} commandes dans la fenêtre de mesure ; "
          f"{polls_failed} lectures échouées sur {polls_ok + polls_failed}")


if __name__ == "__main__":
    main()
