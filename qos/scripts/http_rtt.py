"""Mesure du RTT applicatif (HTTP) vers l'Edge, à travers la session 5G de l'UE.

Pourquoi : l'Edge est exposé par une ClusterIP Kubernetes (ex. 10.43.250.218:8000),
qui en général ne répond pas au ping. On mesure donc aussi le temps aller-retour
d'une petite requête HTTP, comme celles des agents véhicules.

Ce qui est mesuré :
- une requête GET toutes les --interval secondes, sur une connexion gardée ouverte
  (keep-alive, comme les agents véhicules) ;
- le RTT va de l'envoi de la requête à la fin de la réponse : réseau + traitement Edge.
  L'ouverture de connexion TCP n'est JAMAIS comptée : quand il faut (re)connecter,
  la connexion est établie avant de démarrer le chronomètre. Les reconnexions sont
  comptées dans le .meta.json (champ "connections") ;
- chaque requête a UNE heure d'envoi, utilisée à la fois comme horodatage de sa ligne
  rtt_ms et pour le calcul des échecs : la chauffe est donc retirée de façon identique ;
- une ligne loss_pct = requêtes échouées (erreur, délai dépassé, code non 2xx)
  parmi celles envoyées APRÈS la chauffe.

Règles :
- depuis la VM2 (mesures depuis les UE), --bind est obligatoire : aucune requête ne
  peut partir par le réseau de management. En local, il reste facultatif ;
- les proxys de l'environnement sont ignorés (http.client ne les utilise pas) ;
- paramètre invalide (URL, port, chemin, intervalle, délai), adresse source absente,
  Edge injoignable avant le début, ou aucune requête envoyée dans la fenêtre de mesure :
  valeurs vides, statut "failed", code de sortie 1.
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

BIND_REQUIRED_ON = {"vm2"}      # VM des UE : la liaison à l'adresse de l'UE est obligatoire


class Prober:
    """Envoie des GET sur une connexion keep-alive.

    La connexion TCP est (r)ouverte AVANT le chronomètre : le RTT ne contient jamais
    le temps d'établissement de la connexion.
    """

    def __init__(self, host, port, path, bind, timeout, conn_factory=http.client.HTTPConnection):
        self.host, self.port, self.path = host, port, path
        self.bind, self.timeout = bind, timeout
        self.conn_factory = conn_factory
        self.conn = None
        self.connections = 0

    def _ensure_connected(self):
        if self.conn is None:
            source = (self.bind, 0) if self.bind else None
            self.conn = self.conn_factory(self.host, self.port, timeout=self.timeout,
                                          source_address=source)
        if self.conn.sock is None:
            self.conn.connect()
            self.connections += 1

    def probe(self):
        """Renvoie (rtt_ms, None) si 2xx, sinon (None, message d'erreur)."""
        try:
            self._ensure_connected()
        except OSError as e:
            self.close()
            return None, f"connexion : {type(e).__name__}: {e}"
        start = time.perf_counter()
        try:
            self.conn.request("GET", self.path, headers={"Connection": "keep-alive"})
            resp = self.conn.getresponse()
            resp.read()
        except (OSError, http.client.HTTPException) as e:
            self.close()
            return None, f"{type(e).__name__}: {e}"
        rtt = (time.perf_counter() - start) * 1000
        if resp.will_close:          # le serveur ferme : on rouvrira avant la prochaine mesure
            self.close()
        if not 200 <= resp.status < 300:
            return None, f"HTTP {resp.status}"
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


def validate(args):
    """Vérifie les paramètres. Renvoie (hôte, port, None) ou (None, None, message d'erreur)."""
    if args.source_vm in BIND_REQUIRED_ON and not args.bind:
        return None, None, (f"--bind (adresse de l'UE) est obligatoire depuis {args.source_vm} : "
                            "sans liaison, le trafic pourrait passer par le réseau de management")
    url = urlsplit(args.url)
    if url.scheme != "http" or not url.hostname:
        return None, None, f"URL invalide (http://hôte:port attendu) : {args.url}"
    try:
        port = url.port or 80
    except ValueError:
        return None, None, f"port invalide dans l'URL : {args.url}"
    if url.path not in ("", "/") or url.query:
        return None, None, f"l'URL ne doit contenir que http://hôte:port (chemin : --path) : {args.url}"
    if not args.path.startswith("/"):
        return None, None, f"--path doit commencer par / : {args.path}"
    if not args.interval > 0:
        return None, None, f"--interval doit être strictement positif : {args.interval}"
    if not args.timeout > 0:
        return None, None, f"--timeout doit être strictement positif : {args.timeout}"
    if args.bind:
        problem = check_bind_address(args.bind)
        if problem:
            return None, None, problem
    return url.hostname, port, None


def main():
    parser = argparse.ArgumentParser(description="RTT HTTP vers l'Edge")
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--url", required=True, help="ex. http://10.43.250.218:8000")
    parser.add_argument("--path", default="/vehicles", help="ressource GET légère de l'Edge")
    parser.add_argument("--bind", default=None,
                        help="adresse IP de l'UE, ex. 10.61.0.9 (obligatoire sur vm2)")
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
                        "connection": "keep-alive", "rtt_excludes_tcp_connect": True,
                        "timestamp": "send time",
                    })

    def fail(message, **extra):
        stream.write("loss_pct", None, "%", to_iso(utc_now()))
        stream.close("failed", message, **extra)
        print("ÉCHEC de la mesure :", message)
        sys.exit(1)

    host, port, problem = validate(args)
    if problem:
        fail(problem)

    prober = Prober(host, port, args.path, args.bind, args.timeout)
    rtt, error = prober.probe()                      # vérification avant le début
    if rtt is None:
        fail(f"Edge injoignable avant le début de l'essai : {error}")
    prober.close()      # pas de connexion inactive pendant l'attente : rouverte au départ

    start = wait_for_start(run)
    window_start = start + timedelta(seconds=run["warmup_s"])
    window_end = start + timedelta(seconds=run["duration_s"])

    sent, errors, ticks = [], {}, 0
    t0 = time.monotonic()
    while utc_now() < window_end:
        sent_at = utc_now()                          # UNE heure d'envoi par requête
        rtt, error = prober.probe()
        sent.append((sent_at, rtt is not None))
        if rtt is not None:
            stream.write("rtt_ms", f"{rtt:.3f}", "ms", to_iso(sent_at))
        else:
            errors[error] = errors.get(error, 0) + 1
        ticks += 1
        remaining = (window_end - utc_now()).total_seconds()
        pause = min(t0 + ticks * args.interval - time.monotonic(), remaining)
        if pause > 0:
            time.sleep(pause)
    prober.close()

    in_window = [ok for when, ok in sent if window_start <= when < window_end]
    stats = {"requests": len(sent), "replies": sum(ok for _, ok in sent),
             "requests_in_window": len(in_window), "replies_in_window": sum(in_window),
             "connections": prober.connections, "errors": errors}
    loss = loss_after_warmup(sent, window_start, window_end)
    if loss is None:
        fail("aucune requête envoyée dans la fenêtre de mesure (après la chauffe)", **stats)

    stream.write("loss_pct", f"{loss:.2f}", "%", to_iso(utc_now()))
    stream.close("ok", **stats)
    print(f"{stats['replies']}/{stats['requests']} réponses ; échecs après chauffe = {loss:.2f} % ; "
          f"{prober.connections} connexion(s) TCP")
    for message, n in errors.items():
        print(f"  {n} x {message}")


if __name__ == "__main__":
    main()
