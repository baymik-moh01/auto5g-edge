"""Mesure du RTT (ICMP) avec ping.

- une ligne rtt_ms par réponse (horodatage de réception), chauffe comprise :
  c'est analyse.py qui retire la chauffe à partir de l'heure de début de run.json ;
- une ligne loss_pct calculée UNIQUEMENT sur les pings envoyés après la chauffe ;
- une erreur d'exécution (interface absente, ping introuvable...) n'est PAS une perte :
  valeur vide, statut "failed" dans le .meta.json et code de sortie 1.
"""
import argparse
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SLICES, SOURCE_VMS, Stream, load_run, to_iso, utc_now, wait_for_start  # noqa: E402

REPLY = re.compile(r"^\[(\d+\.\d+)\].*icmp_seq=(\d+).*time=([\d.]+) ms", re.M)
SENT = re.compile(r"(\d+) packets transmitted")


def parse_ping(output):
    """Renvoie (réponses [(horodatage_unix, seq, rtt_ms)], nombre envoyé ou None)."""
    replies = [(float(ts), int(seq), rtt) for ts, seq, rtt in REPLY.findall(output)]
    sent = SENT.search(output)
    return replies, (int(sent.group(1)) if sent else None)


def loss_after_warmup(replies, sent, t0, interval, window_start, window_end):
    """Pertes (%) parmi les pings ENVOYÉS dans la fenêtre de mesure.

    L'heure d'envoi du ping n°k est estimée par t0 + (k-1) x intervalle.
    Renvoie None si aucun ping n'a été envoyé dans la fenêtre.
    """
    received = {seq for _, seq, _ in replies}
    in_window = [k for k in range(1, sent + 1)
                 if window_start <= t0 + timedelta(seconds=(k - 1) * interval) < window_end]
    if not in_window:
        return None
    lost = sum(1 for k in in_window if k not in received)
    return 100 * lost / len(in_window)


def main():
    parser = argparse.ArgumentParser(description="Mesure du RTT avec ping")
    parser.add_argument("--run-dir", required=True, help="dossier de l'essai (contient run.json)")
    parser.add_argument("--target", required=True, help="adresse de l'Edge sur N6")
    parser.add_argument("--interface", default=None, help="interface de l'UE, ex. uesimtun0")
    parser.add_argument("--interval", type=float, default=0.2)
    parser.add_argument("--slice", required=True, choices=SLICES)
    parser.add_argument("--source-vm", required=True, choices=SOURCE_VMS)
    parser.add_argument("--ue-id", default="none", help="ex. car01")
    args = parser.parse_args()

    run = load_run(args.run_dir)
    stream_id = f"probe-icmp-{args.source_vm}-{args.ue_id}-{args.slice}"
    stream = Stream(args.run_dir, run, stream_id, args.slice, {
        "tool": "ping", "protocol": "icmp", "role": "probe",
        "source_vm": args.source_vm, "ue_id": args.ue_id,
        "interface": args.interface, "target": args.target,
        "interval_s": args.interval,
    })

    start = wait_for_start(run)
    window_start = start + timedelta(seconds=run["warmup_s"])
    window_end = start + timedelta(seconds=run["duration_s"])
    remaining = (window_end - utc_now()).total_seconds()
    count = int(remaining / args.interval)

    def fail(message):
        stream.write("loss_pct", None, "%", to_iso(utc_now()))
        stream.close("failed", message)
        print("ÉCHEC de la mesure :", message)
        sys.exit(1)

    if count <= 0:
        fail("lancé trop tard : l'essai est déjà terminé")
    if args.interface and not os.path.exists(f"/sys/class/net/{args.interface}"):
        fail(f"interface introuvable : {args.interface}")

    cmd = ["ping", "-D", "-n", "-c", str(count), "-i", str(args.interval)]
    if args.interface:
        cmd += ["-I", args.interface]
    cmd.append(args.target)

    t0 = utc_now()
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=remaining + 30,
                                env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"})
    except FileNotFoundError:
        fail("commande ping introuvable")
    except subprocess.TimeoutExpired:
        fail("ping n'a pas terminé à temps")

    replies, sent = parse_ping(result.stdout)
    # Code 0 = réponses reçues, 1 = aucune réponse (vraie perte), 2 = erreur d'exécution
    if result.returncode not in (0, 1) or sent is None:
        fail(f"ping a échoué (code {result.returncode}) : {result.stderr.strip()}")

    for ts, _, rtt in replies:
        stamp = to_iso(datetime.fromtimestamp(ts, tz=timezone.utc))
        stream.write("rtt_ms", rtt, "ms", stamp)

    loss = loss_after_warmup(replies, sent, t0, args.interval, window_start, window_end)
    stream.write("loss_pct", None if loss is None else f"{loss:.2f}", "%", to_iso(utc_now()))
    stream.close("ok", None if loss is not None else "aucun ping envoyé après la chauffe",
                 packets_sent=sent, replies=len(replies))
    print(f"{len(replies)}/{sent} réponses ; pertes après chauffe = "
          f"{'N/A' if loss is None else f'{loss:.2f} %'}")


if __name__ == "__main__":
    main()
