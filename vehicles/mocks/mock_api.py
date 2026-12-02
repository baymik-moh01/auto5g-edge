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
        self.latest: dict[tuple[str, str], dict] = {}
        self.received_at: dict[tuple[str, str], float] = {}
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


def _ingest(stream: str, p: Position) -> dict:
    if p.vehicle_id not in KNOWN_VEHICLES:
        raise HTTPException(404, "unknown vehicle")
    key = (p.vehicle_id, stream)
    with state.lock:
        # Doublon / hors-ordre : accepte sans ecraser l'etat plus recent.
        if p.sequence > state.last_seq.get(key, -1):
            state.last_seq[key] = p.sequence
            state.latest[key] = p.model_dump(mode="json")
        state.received_at[key] = time.monotonic()   # fraicheur = reception serveur
    return {"accepted": True}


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
        c = state.commands.get(command_id)
        if c is None or c["vehicle_id"] != a.vehicle_id:
            raise HTTPException(404, "unknown command or wrong vehicle")
        if a.status in c["acked"]:
            return {"accepted": True}          # doublon exact : idempotent
        cur = c["status"]
        ok = ((a.status == "RECEIVED" and cur == "SENT")
              or (a.status == "COMPLETED" and cur == "RECEIVED")
              or (a.status == "FAILED" and cur not in ("COMPLETED", "FAILED")))
        if not ok:
            raise HTTPException(409, "invalid lifecycle transition")
        c["status"] = a.status
        c["acked"].add(a.status)
        c[f"{a.status.lower()}_ack_at"] = now_iso()
        state.event(f"COMMAND_{a.status}", c["vehicle_id"], command_id,
                    a.reason or a.status.title())
    return {"accepted": True}


@app.get("/vehicles")
def vehicles():
    out = []
    now = time.monotonic()
    with state.lock:
        for vid in KNOWN_VEHICLES:
            s = state.latest.get((vid, "safety")) or state.latest.get((vid, "telemetry"))
            if s is None:
                continue                       # seulement les vehicules observes
            def active(stream: str) -> bool:
                t = state.received_at.get((vid, stream))
                return t is not None and now - t <= STALE_S
            mine = [c for c in state.commands.values() if c["vehicle_id"] == vid]
            last = mine[-1] if mine else None
            out.append({
                "vehicle_id": vid, "x": s["x"], "y": s["y"], "speed_mps": s["speed_mps"],
                "direction": s["direction"], "battery": s["battery"], "status": s["status"],
                "safety_active": active("safety"), "telemetry_active": active("telemetry"),
                "last_update": now_iso(),
                "last_command": None if last is None else {
                    "command_id": last["command_id"], "action": last["action"],
                    "status": last["status"]},
            })
    return {"vehicles": out}


@app.get("/events")
def events():
    with state.lock:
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
            "created_at": now_iso(), "acked": set()}
        state.event("COMMAND_CREATED", n.vehicle_id, cid, f"{n.action} (mock)")
    return {"command_id": cid}


@app.post("/mock/reset")
def mock_reset():
    with state.lock:
        state.reset()
    return {"reset": True}
