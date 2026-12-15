"""Délais des commandes Edge, à partir des horodatages du SERVEUR Edge.

Interroge GET /events pendant l'essai, puis pendant --grace secondes de plus pour
laisser les commandes en cours atteindre leur échéance (contrat : 15 s).
À lancer sur la même machine que l'Edge (VM1) : la fenêtre de mesure est alors
comparée à des horodatages de la même horloge.

Produit :
  - commands.csv : une ligne par commande (format du contrat) ;
  - commands-edge.csv : métriques command_ack_ms / command_complete_ms (format du contrat).
Seules les commandes créées dans la fenêtre [début + chauffe, fin] sont retenues.

Q13 — complétude : l'API ne renvoie que les 100 derniers événements, gardés en mémoire.
La collecte est marquée "incomplete" (statut du .meta.json, code de sortie 2) si :
  - une réponse pleine (100 événements) ne recoupe pas la réponse précédente :
    des événements ont pu sortir de la liste entre deux lectures ;
  - une réponse non pleine ne contient plus des événements déjà vus :
    l'historique a été remis à zéro (redémarrage de l'Edge) ;
  - la première lecture réussie arrive après le début de la fenêtre de mesure,
    ou la dernière arrive trop tôt avant la fin de la collecte.
Une lecture échouée n'est pas en soi une perte : la continuité est vérifiée
à la lecture réussie suivante.

Résolution des horodatages : si l'Edge écrit l'heure à la seconde près
(2026-12-15T10:00:05Z, sans millisecondes), un délai de 150 ms peut apparaître
comme 0 ou 1000 ms. Le .meta.json indique alors timestamp_resolution = "s",
le script sort avec le code 2 et l'analyse ne calcule pas le respect de l'échéance.

Codes de sortie : 0 = collecte fiable, 1 = échec, 2 = terminé avec avertissement
(collecte incomplète et/ou horodatages à la seconde).
"""
import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SOURCE_VMS, Stream, load_run, parse_iso, to_iso, utc_now, wait_for_start  # noqa: E402

COMMAND_FIELDS = ["run_id", "command_id", "vehicle_id", "created_at",
                  "received_ack_at", "completed_ack_at", "status"]


class EventCollector:
    """Rassemble les événements et vérifie que rien n'a pu être manqué."""

    def __init__(self, cap):
        self.cap = cap
        self.events = {}            # (event_id, timestamp) -> événement
        self.previous = None        # clés de la dernière réponse réussie
        self.first_ok = None
        self.last_ok = None
        self.reasons = []

    def add_response(self, events, when):
        keys = {(e["event_id"], e["timestamp"]) for e in events}
        if self.previous is not None:
            if len(events) >= self.cap:
                if not keys & self.previous:
                    self.reasons.append(f"{to_iso(when)} : réponse pleine ({len(events)}) sans "
                                        "recouvrement avec la lecture précédente")
            elif not set(self.events) <= keys:
                self.reasons.append(f"{to_iso(when)} : des événements déjà vus ont disparu "
                                    "(historique remis à zéro ?)")
        for e in events:
            self.events[(e["event_id"], e["timestamp"])] = e
        self.previous = keys
        self.first_ok = self.first_ok or when
        self.last_ok = when

    def check_coverage(self, window_start, stop, max_gap):
        if self.first_ok is None:
            return
        if self.first_ok > window_start:
            self.reasons.append("première lecture réussie après le début de la fenêtre de mesure")
        if (stop - self.last_ok).total_seconds() > max_gap:
            self.reasons.append("dernière lecture réussie trop tôt avant la fin de la collecte")


# Les proxys de l'environnement (HTTP_PROXY...) sont ignorés : comme pour les agents
# véhicules, la requête doit aller directement à l'Edge, sans détour.
NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


FRACTION = re.compile(r"T\d{2}:\d{2}:\d{2}\.\d+")


def timestamp_resolution(events):
    """'ms' si au moins un horodatage a des fractions de seconde, 's' sinon,
    None s'il n'y a aucun événement pour en juger."""
    stamps = [e["timestamp"] for e in events if e.get("timestamp")]
    if not stamps:
        return None
    return "ms" if any(FRACTION.search(t) for t in stamps) else "s"


def fetch_events(edge_url, timeout=2):
    with NO_PROXY_OPENER.open(f"{edge_url.rstrip('/')}/events", timeout=timeout) as r:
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
    parser.add_argument("--event-cap", type=int, default=100,
                        help="nombre maximal d'événements renvoyés par /events (contrat : 100)")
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

    collector = EventCollector(args.event_cap)
    polls_ok, polls_failed, last_error = 0, 0, None
    while utc_now() < stop:
        try:
            collector.add_response(fetch_events(args.edge_url), utc_now())
            polls_ok += 1
        except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError) as e:
            polls_failed += 1
            last_error = str(e)
        time.sleep(args.poll)
    collector.check_coverage(window_start, stop, max_gap=args.poll + 3)

    if polls_ok == 0:
        stream.write("command_ack_ms", None, "ms", to_iso(utc_now()))
        stream.close("failed", f"API Edge injoignable : {last_error}", polls_failed=polls_failed)
        print("ÉCHEC : aucune lecture de /events n'a réussi")
        sys.exit(1)

    commands = build_commands(collector.events.values(), window_start, window_end)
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
    complete = not collector.reasons
    resolution = timestamp_resolution(collector.events.values())
    stream.close("ok" if complete else "incomplete",
                 None if complete else "collecte d'événements possiblement incomplète",
                 collection_complete=complete, incomplete_reasons=collector.reasons,
                 timestamp_resolution=resolution,
                 commands=len(commands), polls_ok=polls_ok, polls_failed=polls_failed,
                 last_poll_error=last_error)
    print(f"{len(commands)} commandes dans la fenêtre de mesure ; "
          f"{polls_failed} lectures échouées sur {polls_ok + polls_failed}")
    warning = False
    if not complete:
        print("ATTENTION : collecte INCOMPLÈTE —", "; ".join(collector.reasons))
        warning = True
    if resolution == "s":
        print("ATTENTION : horodatages de l'Edge à la SECONDE — délais en ms imprécis, "
              "échéance de 1000 ms non mesurable")
        warning = True
    if warning:
        sys.exit(2)


if __name__ == "__main__":
    main()
