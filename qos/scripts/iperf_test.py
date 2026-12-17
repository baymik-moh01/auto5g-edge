"""Débit (TCP ou UDP), gigue et pertes (UDP) avec iPerf3.

- la chauffe est retirée par iPerf3 lui-même (option -O) : le résultat ne couvre que
  la fenêtre [début + chauffe, fin de l'essai] définie dans run.json ;
- valeurs lues côté récepteur ;
- rôle "probe" (sonde) ou "load" (charge concurrente) : jamais mélangés à l'analyse ;
- toute erreur (iperf3 absent, JSON invalide, champ manquant, serveur injoignable)
  donne des valeurs vides, le statut "failed" et le code de sortie 1.
"""
import argparse
import json
import math
import os
import subprocess
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SLICES, SOURCE_VMS, Stream, load_run, to_iso, utc_now, wait_for_start  # noqa: E402

UNITS = {"throughput_mbps": "Mbit/s", "jitter_ms": "ms", "loss_pct": "%"}


def metrics_for(mode):
    return ["throughput_mbps"] + (["jitter_ms", "loss_pct"] if mode == "udp" else [])


def parse_iperf_json(text, mode):
    """Renvoie {métrique: valeur texte}. Lève ValueError si la sortie est inutilisable."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"sortie JSON invalide : {e}")
    if not isinstance(data, dict):
        raise ValueError("sortie JSON inattendue")
    if data.get("error"):
        raise ValueError(f"iperf3 : {data['error']}")
    try:
        end = data["end"]
        received = end.get("sum_received") or end["sum"]
        values = {"throughput_mbps": f"{received['bits_per_second'] / 1e6:.3f}"}
        if mode == "udp":
            values["jitter_ms"] = f"{received['jitter_ms']:.3f}"
            values["loss_pct"] = f"{received['lost_percent']:.2f}"
    except (KeyError, TypeError) as e:
        raise ValueError(f"champ manquant dans la sortie iperf3 : {e}")
    return values


def main():
    parser = argparse.ArgumentParser(description="Mesure débit / gigue / pertes avec iPerf3")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--server", required=True, help="serveur iPerf3 sur N6")
    parser.add_argument("--port", type=int, default=5201)
    parser.add_argument("--bind", default=None, help="adresse IP de l'UE")
    parser.add_argument("--mode", required=True, choices=["tcp", "udp"])
    parser.add_argument("--bitrate", default="1M", help="débit UDP envoyé")
    parser.add_argument("--role", required=True, choices=["probe", "load"])
    parser.add_argument("--slice", required=True, choices=SLICES)
    parser.add_argument("--source-vm", required=True, choices=SOURCE_VMS)
    parser.add_argument("--ue-id", default="none")
    args = parser.parse_args()

    run = load_run(args.run_dir)
    stream_id = f"{args.role}-{args.mode}-{args.source_vm}-{args.ue_id}-{args.slice}-p{args.port}"
    stream = Stream(args.run_dir, run, stream_id, args.slice, {
        "tool": "iperf3", "protocol": args.mode, "role": args.role,
        "source_vm": args.source_vm, "ue_id": args.ue_id, "bind": args.bind,
        "server": args.server, "port": args.port,
        "bitrate": args.bitrate if args.mode == "udp" else None,
    })

    def fail(message):
        stamp = to_iso(utc_now())
        for m in metrics_for(args.mode):
            stream.write(m, None, UNITS[m], stamp)
        stream.close("failed", message)
        print("ÉCHEC de la mesure :", message)
        sys.exit(1)

    start = wait_for_start(run)
    end_time = start + timedelta(seconds=run["duration_s"])
    elapsed = (utc_now() - start).total_seconds()
    omit = max(0, math.ceil(run["warmup_s"] - elapsed))
    measure = int((end_time - utc_now()).total_seconds() - omit)
    if measure <= 0:
        fail("lancé trop tard : plus de temps de mesure après la chauffe")

    cmd = ["iperf3", "-c", args.server, "-p", str(args.port),
           "-t", str(measure), "-O", str(omit), "-J"]
    if args.mode == "udp":
        cmd += ["-u", "-b", args.bitrate]
    if args.bind:
        cmd += ["-B", args.bind]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True,
                                timeout=measure + omit + 30)
    except FileNotFoundError:
        fail("commande iperf3 introuvable")
    except subprocess.TimeoutExpired:
        fail("iperf3 n'a pas terminé à temps")

    # Q11 : un code de sortie non nul est un échec, même si le JSON est lisible
    if result.returncode != 0:
        detail = result.stderr.strip()
        try:
            detail = json.loads(result.stdout).get("error") or detail
        except (json.JSONDecodeError, AttributeError):
            pass
        fail(f"iperf3 a échoué (code {result.returncode}) : {detail}")

    try:
        values = parse_iperf_json(result.stdout, args.mode)
    except ValueError as e:
        fail(str(e))

    stamp = to_iso(utc_now())
    for m in metrics_for(args.mode):
        stream.write(m, values[m], UNITS[m], stamp)
    stream.close("ok", omit_s=omit, measured_s=measure)
    for m in metrics_for(args.mode):
        print(f"{m:16} = {values[m]} {UNITS[m]}")


if __name__ == "__main__":
    main()
