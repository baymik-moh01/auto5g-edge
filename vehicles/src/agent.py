"""Agent reseau d'un vehicule : mouvement + telemetrie + securite + commandes.

Un processus = un vehicule (chaque UE a ses propres interfaces TUN / IP).

    python3 vehicles/src/agent.py --vehicle CAR-01

Configuration (variables d'environnement, ou options CLI) :
    EDGE_URL              defaut http://127.0.0.1:8000
    SAFETY_SOURCE_IP      IP source du flux Safety (vide = pas de binding)
    TELEMETRY_SOURCE_IP   IP source du flux Telemetry (vide = pas de binding)

Si une IP source est donnee, le socket est lie a cette IP. En cas d'echec
(IP absente, route invalide), la requete ECHOUE et est journalisee : il n'y
a jamais de repli silencieux sur le reseau de management.
"""
from __future__ import annotations

import argparse
import logging
import os
import signal
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone

import requests
from requests.adapters import HTTPAdapter

from simulator import DEFAULT_VEHICLES, Vehicle

log = logging.getLogger("vehicle-agent")

# Parametres du contrat (simulation.md) ; garder fixes pendant les comparaisons.
MOVE_STEP_S = 0.100
POSITION_PERIOD_S = 0.500
POLL_PERIOD_S = 0.200
COMPLETION_TIMEOUT_S = 15.0   # mesure localement depuis la reception
HTTP_TIMEOUT_S = 1.0          # < periode d'envoi : un envoi bloque ne s'empile pas


def utc_now() -> str:
    return (datetime.now(timezone.utc)
            .isoformat(timespec="milliseconds").replace("+00:00", "Z"))


# ------------------------------------------------------------------ HTTP / binding
class _BoundAdapter(HTTPAdapter):
    """Adapter requests qui lie le socket sortant a une IP source."""

    def __init__(self, source_ip: str | None, **kw):
        self._source_ip = source_ip
        super().__init__(**kw)

    def init_poolmanager(self, connections, maxsize, block=False, **pool_kwargs):
        if self._source_ip:
            pool_kwargs["source_address"] = (self._source_ip, 0)
        super().init_poolmanager(connections, maxsize, block=block, **pool_kwargs)


def make_session(source_ip: str | None) -> requests.Session:
    s = requests.Session()
    # Ne jamais utiliser les proxies de l'environnement (HTTP_PROXY, etc.) :
    # ils pourraient contourner le binding sur IP source (revue PR #5, B09).
    s.trust_env = False
    adapter = _BoundAdapter(source_ip or None)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    return s


# -------------------------------------------------------------------- agent
@dataclass
class _CommandRecord:
    """Suivi local d'une commande (deduplication par command_id)."""
    command_id: str
    received_at: float
    received_acked: bool = False
    result_status: str | None = None     # COMPLETED / FAILED une fois connu
    result_speed: float = 0.0
    result_reason: str | None = None
    final_acked: bool = False
    # Corps des ACK, construits UNE fois puis renvoyes tels quels aux retries
    # (le serveur rejette en 409 un doublon different de l'original).
    received_body: dict | None = None
    final_body: dict | None = None


class VehicleAgent:
    def __init__(self, vehicle: Vehicle, edge_url: str,
                 safety_ip: str | None = None, telemetry_ip: str | None = None):
        self.vehicle = vehicle
        self.edge_url = edge_url.rstrip("/")
        self.stop_event = threading.Event()
        self.threads: list[threading.Thread] = []
        # Une session par thread : requests.Session n'est pas thread-safe.
        self._telemetry_session = make_session(telemetry_ip)
        self._safety_pos_session = make_session(safety_ip)
        self._safety_cmd_session = make_session(safety_ip)
        self._seq = {"telemetry": 0, "safety": 0}   # sequence par flux
        self._records: dict[str, _CommandRecord] = {}
        self._rec_lock = threading.Lock()
        self.stats = {"telemetry_ok": 0, "telemetry_err": 0,
                      "safety_ok": 0, "safety_err": 0,
                      "commands_received": 0, "acks_sent": 0, "ack_errors": 0}
        self._last_err_log: dict[str, float] = {}

    # ---------------------------------------------------------- utilitaires
    def _warn_ratelimited(self, key: str, msg: str, *args) -> None:
        now = time.monotonic()
        if now - self._last_err_log.get(key, 0.0) >= 5.0:
            self._last_err_log[key] = now
            log.warning(msg, *args)

    def _periodic(self, period: float, fn) -> None:
        """Appelle fn toutes les `period` s sur une echeance fixe (sans derive)."""
        nxt = time.monotonic()
        while not self.stop_event.is_set():
            fn()
            nxt += period
            delay = nxt - time.monotonic()
            if delay < 0:                 # en retard : on resynchronise
                nxt = time.monotonic()
                delay = 0
            self.stop_event.wait(delay)

    # ------------------------------------------------------------ mouvement
    def _motion_loop(self) -> None:
        last = time.monotonic()
        nxt = last
        while not self.stop_event.is_set():
            nxt += MOVE_STEP_S
            now = time.monotonic()
            dt = now - last            # temps reel ecoule, pas un pas fixe
            last = now
            for res in self.vehicle.step(dt):
                self._on_command_result(res)
            self.stop_event.wait(max(0.0, nxt - time.monotonic()))

    # ------------------------------------------------------------ positions
    def _send_position(self, stream: str) -> None:
        path = "/telemetry" if stream == "telemetry" else "/safety/position"
        session = (self._telemetry_session if stream == "telemetry"
                   else self._safety_pos_session)
        payload = self.vehicle.snapshot()
        payload["sequence"] = self._seq[stream]
        payload["timestamp"] = utc_now()
        self._seq[stream] += 1         # incremente meme si l'envoi echoue
        try:
            r = session.post(self.edge_url + path, json=payload,
                             timeout=HTTP_TIMEOUT_S)
            if r.status_code == 200:
                self.stats[f"{stream}_ok"] += 1
            else:
                self.stats[f"{stream}_err"] += 1
                self._warn_ratelimited(stream, "%s -> HTTP %s", path, r.status_code)
        except requests.RequestException as e:
            self.stats[f"{stream}_err"] += 1
            self._warn_ratelimited(stream, "%s echec: %s", path, e)

    # ------------------------------------------------------------- commandes
    def _poll_commands(self) -> None:
        url = f"{self.edge_url}/vehicles/{self.vehicle.vehicle_id}/commands"
        try:
            r = self._safety_cmd_session.get(url, timeout=HTTP_TIMEOUT_S)
            if r.status_code == 200:
                for cmd in r.json().get("commands", []):
                    self._handle_command(cmd)
            else:
                self._warn_ratelimited("poll", "poll commandes -> HTTP %s", r.status_code)
        except (requests.RequestException, ValueError) as e:
            self._warn_ratelimited("poll", "poll commandes echec: %s", e)
        self._flush_acks()

    def _handle_command(self, cmd: dict) -> None:
        cid = cmd.get("command_id")
        if not cid or cmd.get("vehicle_id") != self.vehicle.vehicle_id:
            return
        with self._rec_lock:
            if cid in self._records:
                return             # doublon : jamais ré-execute ; l'ACK sera relance
            self._records[cid] = _CommandRecord(cid, time.monotonic())
        self.stats["commands_received"] += 1
        try:
            superseded = self.vehicle.apply_command(
                cid, cmd.get("action"), cmd.get("target_speed_mps"))
        except (ValueError, TypeError) as e:
            self._on_command_result_raw(cid, "FAILED", self.vehicle.speed, f"invalid: {e}")
            return
        if superseded:
            self._on_command_result(superseded)
        log.info("commande %s %s recue (cible %s m/s)", cid, cmd.get("action"),
                 cmd.get("target_speed_mps"))

    def _on_command_result(self, res) -> None:
        self._on_command_result_raw(res.command_id, res.status, res.speed_mps, res.reason)

    def _on_command_result_raw(self, cid, status, speed, reason) -> None:
        with self._rec_lock:
            rec = self._records.get(cid)
            if rec and rec.result_status is None:
                rec.result_status, rec.result_speed, rec.result_reason = status, speed, reason

    def _build_ack(self, status: str, speed: float, reason: str | None = None) -> dict:
        body = {"vehicle_id": self.vehicle.vehicle_id, "status": status,
                "speed_mps": round(speed, 3), "timestamp": utc_now()}
        if reason:
            body["reason"] = reason
        return body

    def _post_ack(self, cid: str, body: dict) -> bool:
        """Envoie un ACK deja construit. True si considere livre (inutile de le renvoyer)."""
        status = body["status"]
        try:
            r = self._safety_cmd_session.post(
                f"{self.edge_url}/commands/{cid}/ack", json=body, timeout=HTTP_TIMEOUT_S)
        except requests.RequestException as e:
            self.stats["ack_errors"] += 1
            self._warn_ratelimited("ack", "ACK %s %s echec: %s", cid, status, e)
            return False
        if r.status_code == 200:
            self.stats["acks_sent"] += 1
            return True
        if r.status_code in (404, 409):   # inconnue / transition refusee : inutile de retenter
            self.stats["ack_errors"] += 1
            log.warning("ACK %s %s refuse (HTTP %s), abandon", cid, status, r.status_code)
            return True
        self.stats["ack_errors"] += 1
        self._warn_ratelimited("ack", "ACK %s -> HTTP %s", cid, r.status_code)
        return False

    def _flush_acks(self) -> None:
        """Envoie dans l'ordre RECEIVED puis resultat ; reessaie ce qui a echoue."""
        now = time.monotonic()
        with self._rec_lock:
            records = [r for r in self._records.values() if not r.final_acked]
        for rec in records:
            # Delai d'execution depasse : FAILED (mesure locale depuis la reception).
            if rec.result_status is None and now - rec.received_at > COMPLETION_TIMEOUT_S:
                self._on_command_result_raw(rec.command_id, "FAILED",
                                            self.vehicle.speed, "timeout")
            if not rec.received_acked:
                if rec.received_body is None:
                    rec.received_body = self._build_ack("RECEIVED", self.vehicle.speed)
                rec.received_acked = self._post_ack(rec.command_id, rec.received_body)
                if not rec.received_acked:
                    continue
            if rec.result_status and not rec.final_acked:
                if rec.final_body is None:
                    rec.final_body = self._build_ack(rec.result_status, rec.result_speed,
                                                     rec.result_reason)
                rec.final_acked = self._post_ack(rec.command_id, rec.final_body)

    # ------------------------------------------------------------ cycle de vie
    def start(self) -> None:
        targets = [
            ("motion", self._motion_loop),
            ("telemetry", lambda: self._periodic(POSITION_PERIOD_S,
                                                 lambda: self._send_position("telemetry"))),
            ("safety", lambda: self._periodic(POSITION_PERIOD_S,
                                              lambda: self._send_position("safety"))),
            ("poll", lambda: self._periodic(POLL_PERIOD_S, self._poll_commands)),
        ]
        for name, fn in targets:
            t = threading.Thread(target=fn, name=f"{self.vehicle.vehicle_id}-{name}",
                                 daemon=True)
            t.start()
            self.threads.append(t)

    def stop(self) -> None:
        self.stop_event.set()
        for t in self.threads:
            t.join(timeout=2.0)


# ---------------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Agent vehicule Auto5G Edge")
    p.add_argument("--vehicle", required=True, choices=sorted(DEFAULT_VEHICLES))
    p.add_argument("--edge-url", default=os.environ.get("EDGE_URL", "http://127.0.0.1:8000"))
    p.add_argument("--safety-ip", default=os.environ.get("SAFETY_SOURCE_IP") or None)
    p.add_argument("--telemetry-ip", default=os.environ.get("TELEMETRY_SOURCE_IP") or None)
    p.add_argument("--log-level", default="INFO")
    a = p.parse_args(argv)
    logging.basicConfig(level=a.log_level.upper(),
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    vehicle = Vehicle(DEFAULT_VEHICLES[a.vehicle])
    agent = VehicleAgent(vehicle, a.edge_url, a.safety_ip, a.telemetry_ip)
    log.info("%s -> %s (safety_ip=%s, telemetry_ip=%s)", a.vehicle, a.edge_url,
             a.safety_ip or "non lie", a.telemetry_ip or "non lie")
    agent.start()

    stop = threading.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    try:
        while not stop.wait(5.0):
            s = vehicle.snapshot()
            log.info("x=%.1f y=%.1f v=%.1f %s | %s", s["x"], s["y"], s["speed_mps"],
                     s["status"], agent.stats)
    finally:
        agent.stop()


if __name__ == "__main__":
    main()
