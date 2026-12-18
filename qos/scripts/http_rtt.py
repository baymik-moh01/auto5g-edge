"""Mesure du RTT applicatif (HTTP) vers l'Edge, à travers la session 5G de l'UE.

Pourquoi : l'Edge est exposé par une ClusterIP Kubernetes (ex. 10.43.250.218:8000),
qui en général ne répond pas au ping. On mesure donc aussi le temps aller-retour
d'une petite requête HTTP, comme celles des agents véhicules.

- une requête GET toutes les --interval secondes, sur une connexion gardée ouverte
  (keep-alive, comme les agents véhicules) : on mesure donc réseau + traitement Edge,
  sans le temps d'ouverture de connexion TCP ;
- une ligne rtt_ms par réponse 2xx (chauffe comprise : analyse.py la retire) ;
- une ligne loss_pct = requêtes échouées (erreur, délai dépassé, code non 2xx)
  parmi celles envoyées APRÈS la chauffe ;
- liaison stricte à l'adresse de l'UE (--bind) : aucun repli sur une autre adresse ;
- les proxys de l'environnement sont ignorés (http.client ne les utilise pas) ;
- erreur de configuration (adresse source absente, Edge injoignable avant le début,
  URL invalide) : valeurs vides, statut "failed", code de sortie 1.
Dans le rapport, ce RTT est noté "HTTP" et ne doit pas être confondu avec le RTT ICMP.
"""
import argparse
import http.client
import os
import socket
import sys
import time
from datetime import timedelta
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SLICES, SOURCE_VMS, Stream, load_run, to_iso, utc_now, wait_for_start  # noqa: E402


class Prober:
    """Envoie des GET sur une connexion keep-alive ; la rouvre après une erreur."""

    def __init__(self, host, port, path, bind, timeout):
        self.host, self.port, self.path = host, port, path
        self.bind, self.timeout = bind, timeout
        self.conn = None

    def _connect(self):
        source = (self.bind, 0) if self.bind else None
        self.conn = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout,
                                               source_address=source)

    def probe(self):
        """Renvoie (rtt_ms, None) si 2xx, sinon (None, message d'erreur)."""
        if self.conn is None:
            self._connect()
        start = time.perf_counter()
        try:
            self.conn.request("GET", self.path, headers={"Connection": "keep-alive"})
            resp = self.conn.getresponse()
            resp.read()
        except (OSError, http.client.HTTPException) as e:
            self.close()
            return None, f"{type(e).__name__}: {e}"
        rtt = (time.perf_counter() - start) * 1000
        if not 200 <= resp.status < 300:
            return None, f"HTTP {resp.status}"
        if resp.getheader("Connection", "").lower() == "close":
            self.close()
        return rtt, None

    def close(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None


def loss_after_warmup(sent, window_start, window_end):
    """sent = [(heure d'envoi, réussi?)]. Pertes (%) parmi les envois de la fenêtre."""
    in_window = [ok for when, ok in sent if window_start <= when < window_end]
    if not in_window:
        return None
    return 100 * in_window.count(False) / len(in_window)


def check_bind_address(ip):
    """Vérifie que l'adresse source existe sur la machine (sinon : erreur de configuration)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind((ip, 0))
    except OSError as e:
        return f"adresse source {ip} introuvable sur cette machine : {e}"
    return None


def main():
    parser = argparse.ArgumentParser(description="RTT HTTP vers l'Edge")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--url", required=True, help="ex. http://10.43.250.218:8000")
    parser.add_argument("--path", default="/vehicles", help="ressource GET légère de l'Edge")
    parser.add_argument("--bind", default=None, help="adresse IP de l'UE, ex. 10.61.0.9")
    parser.add_argument("--interval", type=float, default=0.2)
    parser.add_argument("--timeout", type=float, default=2.0, help="délai max d'une requête (s)")
    parser.add_argument("--slice", required=True, choices=SLICES)
    parser.add_argument("--source-vm", required=True, choices=SOURCE_VMS)
    parser.add_argument("--ue-id", default="none")
    args = parser.parse_args()

    run = load_run(args.run_dir)
    stream = Stream(args.run_dir, run, f"probe-http-{args.source_vm}-{args.ue_id}-{args.slice}",
                    args.slice, {
                        "tool": "http-get", "protocol": "http", "role": "probe",
                        "source_vm": args.source_vm, "ue_id": args.ue_id,
                        "bind": args.bind, "target": args.url, "path": args.path,
                        "interval_s": args.interval, "timeout_s": args.timeout,
                        "connection": "keep-alive",
                    })

    def fail(message):
        stream.write("loss_pct", None, "%", to_iso(utc_now()))
        stream.close("failed", message)
        print("ÉCHEC de la mesure :", message)
        sys.exit(1)

    url = urlsplit(args.url)
    if url.scheme != "http" or not url.hostname:
        fail(f"URL invalide (http://hôte:port attendu) : {args.url}")
    if args.bind:
        problem = check_bind_address(args.bind)
        if problem:
            fail(problem)

    prober = Prober(url.hostname, url.port or 80, args.path, args.bind, args.timeout)
    rtt, error = prober.probe()                      # vérification avant le début
    if rtt is None:
        fail(f"Edge injoignable avant le début de l'essai : {error}")

    start = wait_for_start(run)
    window_start = start + timedelta(seconds=run["warmup_s"])
    window_end = start + timedelta(seconds=run["duration_s"])

    sent, errors, ticks = [], {}, 0
    t0 = time.monotonic()
    while utc_now() < window_end:
        when = utc_now()
        rtt, error = prober.probe()
        sent.append((when, rtt is not None))
        if rtt is not None:
            stream.write("rtt_ms", f"{rtt:.3f}", "ms", to_iso(utc_now()))
        else:
            errors[error] = errors.get(error, 0) + 1
        ticks += 1
        pause = t0 + ticks * args.interval - time.monotonic()
        if pause > 0:
            time.sleep(pause)
    prober.close()

    loss = loss_after_warmup(sent, window_start, window_end)
    stream.write("loss_pct", None if loss is None else f"{loss:.2f}", "%", to_iso(utc_now()))
    ok = sum(1 for _, s in sent if s)
    stream.close("ok", None if loss is not None else "aucune requête envoyée après la chauffe",
                 requests=len(sent), replies=ok, errors=errors)
    print(f"{ok}/{len(sent)} réponses ; échecs après chauffe = "
          f"{'N/A' if loss is None else f'{loss:.2f} %'}")
    for message, n in errors.items():
        print(f"  {n} x {message}")


if __name__ == "__main__":
    main()
