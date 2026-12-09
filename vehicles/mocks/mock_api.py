"""API Edge factice (mock) conforme a contracts/api.md v1.0.

Sert a developper et tester l'agent SANS infrastructure 5G ni FastAPI reel.
Ce n'est PAS l'Edge de production : pas de detection de risque. Les
commandes sont injectees a la main via les routes /mock/* (hors contrat).

    uvicorn mock_api:app --app-dir vehicles/mocks --port 8000

Routes du contrat : /health, /telemetry, /safety/position,
/vehicles/{id}/commands, /commands/{id}/ack, /vehicles, /events.
Routes de test (hors contrat) : POST /mock/commands, POST /mock/reset.
"""
from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

KNOWN_VEHICLES = ("CAR-01", "CAR-02")
TARGETS = {"STOP": 0.0, "SLOW_DOWN": 3.0, "RESUME": 10.0}
STALE_S = 2.0
RECEIPT_TIMEOUT_S = 5.0       # reception ACK : 5 s apres la creation (simulation.md)
COMPLETION_TIMEOUT_S = 15.0    # execution : 15 s apres la creation (simulation.md)

Direction = Literal["NORTH", "SOUTH", "EAST", "WEST"]
VStatus = Literal["MOVING", "SLOWING", "STOPPED"]


def now_iso() -> str:
    return (datetime.now(timezone.utc)
            .isoformat(timespec="milliseconds").replace("+00:00", "Z"))


class Position(BaseModel):
    vehicle_id: str
    sequence: int = Field(ge=0)
    timestamp: datetime
    x: float = Field(ge=0, le=200, allow_inf_nan=False)
    y: float = Field(ge=0, le=200, allow_inf_nan=False)
    speed_mps: float = Field(ge=0, allow_inf_nan=False)
    direction: Direction
    battery: float = Field(ge=0, le=100, allow_inf_nan=False)
    status: VStatus


class Ack(BaseModel):
    vehicle_id: str
    status: Literal["RECEIVED", "COMPLETED", "FAILED"]
    speed_mps: float = Field(ge=0, allow_inf_nan=False)
    timestamp: datetime
    reason: Optional[str] = None


class NewCommand(BaseModel):
    vehicle_id: str
    action: Literal["STOP", "SLOW_DOWN", "RESUME"]
    target_speed_mps: Optional[float] = None


class State:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.reset()

    def reset(self) -> None:
        self.last_seq: dict[tuple[str, str], int] = {}
        # Reception serveur du dernier echantillon NOUVEAU valide, par flux.
        self.received_at: dict[tuple[str, str], float] = {}
        # Etat affiche par vehicule : echantillon valide le plus recent, tous flux confondus.
        self.display: dict[str, dict] = {}
        self.commands: dict[str, dict] = {}
        self.events: list[dict] = []
        self.n_cmd = 0
        self.n_ev = 0

    def event(self, type_: str, vehicle_id: str, command_id: Optional[str], msg: str) -> None:
        self.n_ev += 1
        self.events.append({"event_id": f"EV-{self.n_ev:03d}", "timestamp": now_iso(),
                            "type": type_, "vehicle_id": vehicle_id,
                            "command_id": command_id, "message": msg})
        del self.events[:-100]          # max 100, ordre chronologique


app = FastAPI(title="Auto5G Edge - mock API (contract v1.0)")
state = State()


def _utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def _ingest(stream: str, p: Position) -> dict:
    if p.vehicle_id not in KNOWN_VEHICLES:
        raise HTTPException(404, "unknown vehicle")
    key = (p.vehicle_id, stream)
    with state.lock:
        # Doublon / hors-ordre : accepte, mais ne rafraichit RIEN
        # (ni l'etat, ni l'activite du flux).
        if p.sequence <= state.last_seq.get(key, -1):
            return {"accepted": True}
        state.last_seq[key] = p.sequence
        state.received_at[key] = time.monotonic()        # fraicheur du flux
        # L'etat affiche vient de l'echantillon valide le plus recent, tous flux
        # confondus (horodatage du vehicule ; a egalite, la reception la plus recente).
        ts = _utc(p.timestamp)
        cur = state.display.get(p.vehicle_id)
        if cur is None or ts >= cur["ts"]:
            state.display[p.vehicle_id] = {
                "ts": ts, "sample": p.model_dump(mode="json"),
                "received_iso": now_iso()}               # last_update = reception serveur
    return {"accepted": True}


def _expire_commands() -> None:
    """Applique les delais de simulation.md. A appeler sous state.lock."""
    now = time.monotonic()
    for c in state.commands.values():
        age = now - c["created_mono"]
        if c["status"] in ("PENDING", "SENT") and age > RECEIPT_TIMEOUT_S:
            reason = "receipt timeout"
        elif c["status"] == "RECEIVED" and age > COMPLETION_TIMEOUT_S:
            reason = "completion timeout"
        else:
            continue
        c["status"] = "FAILED"
        c["failed_at"] = now_iso()
        state.event("COMMAND_FAILED", c["vehicle_id"], c["command_id"], reason)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/telemetry")
def telemetry(p: Position):
    return _ingest("telemetry", p)


@app.post("/safety/position")
def safety_position(p: Position):
    return _ingest("safety", p)


@app.get("/vehicles/{vehicle_id}/commands")
def get_commands(vehicle_id: str):
    if vehicle_id not in KNOWN_VEHICLES:
        raise HTTPException(404, "unknown vehicle")
    out = []
    with state.lock:
        _expire_commands()
        for c in state.commands.values():
            if c["vehicle_id"] == vehicle_id and c["status"] in ("PENDING", "SENT"):
                if c["status"] == "PENDING":
                    c["status"] = "SENT"
                    c["dispatched_at"] = now_iso()
                out.append({k: c[k] for k in ("command_id", "vehicle_id", "action",
                                              "target_speed_mps", "status", "created_at")})
    return {"commands": out}


@app.post("/commands/{command_id}/ack")
def ack(command_id: str, a: Ack):
    with state.lock:
        _expire_commands()
        c = state.commands.get(command_id)
        if c is None or c["vehicle_id"] != a.vehicle_id:
            raise HTTPException(404, "unknown command or wrong vehicle")
        body = a.model_dump(mode="json")
        if a.status in c["acked"]:
            # Doublon identique : idempotent (200). Contenu different : 409.
            if c["ack_payloads"].get(a.status, body) == body:
                return {"accepted": True}
            raise HTTPException(409, "conflicting duplicate ACK")
        cur = c["status"]
        ok = ((a.status == "RECEIVED" and cur == "SENT")
              or (a.status == "COMPLETED" and cur == "RECEIVED")
              or (a.status == "FAILED" and cur not in ("COMPLETED", "FAILED")))
        if not ok:
            raise HTTPException(409, "invalid lifecycle transition")
        c["status"] = a.status
        c["acked"].add(a.status)
        c["ack_payloads"][a.status] = body
        c[f"{a.status.lower()}_ack_at"] = now_iso()
        state.event(f"COMMAND_{a.status}", c["vehicle_id"], command_id,
                    a.reason or a.status.title())
    return {"accepted": True}


@app.get("/vehicles")
def vehicles():
    out = []
    now = time.monotonic()
    with state.lock:
        _expire_commands()
        for vid in KNOWN_VEHICLES:
            d = state.display.get(vid)
            if d is None:
                continue                       # seulement les vehicules observes
            s = d["sample"]

            def active(stream: str) -> bool:
                t = state.received_at.get((vid, stream))
                return t is not None and now - t <= STALE_S
            mine = [c for c in state.commands.values() if c["vehicle_id"] == vid]
            last = mine[-1] if mine else None
            out.append({
                "vehicle_id": vid, "x": s["x"], "y": s["y"], "speed_mps": s["speed_mps"],
                "direction": s["direction"], "battery": s["battery"], "status": s["status"],
                "safety_active": active("safety"), "telemetry_active": active("telemetry"),
                "last_update": d["received_iso"],
                "last_command": None if last is None else {
                    "command_id": last["command_id"], "action": last["action"],
                    "status": last["status"]},
            })
    return {"vehicles": out}


@app.get("/events")
def events():
    with state.lock:
        _expire_commands()
        return {"events": list(state.events)}


# ---------------------------------------------------- routes de test (hors contrat)
@app.post("/mock/commands")
def mock_create_command(n: NewCommand):
    if n.vehicle_id not in KNOWN_VEHICLES:
        raise HTTPException(404, "unknown vehicle")
    with state.lock:
        state.n_cmd += 1
        cid = f"CMD-{state.n_cmd:03d}"
        target = TARGETS[n.action] if n.target_speed_mps is None else n.target_speed_mps
        state.commands[cid] = {
            "command_id": cid, "vehicle_id": n.vehicle_id, "action": n.action,
            "target_speed_mps": target, "status": "PENDING",
            "created_at": now_iso(), "created_mono": time.monotonic(),
            "acked": set(), "ack_payloads": {}}
        state.event("COMMAND_CREATED", n.vehicle_id, cid, f"{n.action} (mock)")
    return {"command_id": cid}


@app.post("/mock/reset")
def mock_reset():
    with state.lock:
        state.reset()
    return {"reset": True}
