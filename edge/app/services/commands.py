"""Command lifecycle: PENDING -> SENT -> RECEIVED -> COMPLETED, FAILED on error/timeout."""
from fastapi import HTTPException

from .store import (ACTIVE_STATUSES, COMPLETION_TIMEOUT_S, RECEIPT_TIMEOUT_S,
                    TARGET_SPEED, add_event, commands, iso, now, state)


def public(c):
    return {k: v for k, v in c.items() if not k.startswith("_")}


def has_active(vehicle_id):
    return any(c["vehicle_id"] == vehicle_id and c["status"] in ACTIVE_STATUSES
               for c in commands.values())


def create_command(vehicle_id, action, risk_msg=None):
    cid = f"CMD-{len(commands) + 1:03d}"
    t = now()
    if risk_msg:
        add_event("COLLISION_RISK", vehicle_id, risk_msg, cid)
    commands[cid] = {
        "command_id": cid, "vehicle_id": vehicle_id, "action": action,
        "target_speed_mps": TARGET_SPEED[action], "status": "PENDING",
        "created_at": iso(t), "_created": t, "_times": {},
    }
    add_event("COMMAND_CREATED", vehicle_id, f"{action} created", cid)


def update_control(c):
    """Update the car's control state from what really happened to a command."""
    v = state.get(c["vehicle_id"])
    if v is None:
        return
    if c["status"] == "COMPLETED":
        v["slowed"] = c["action"] != "RESUME"
        v["maybe_slowed"] = False
    elif c["action"] != "RESUME" and "dispatched" in c["_times"]:
        v["maybe_slowed"] = True  # failed, but the car may have started braking


def fail_command(c, reason):
    c["status"] = "FAILED"
    update_control(c)
    add_event("COMMAND_FAILED", c["vehicle_id"], reason, c["command_id"])


def expire_commands():
    t = now()
    for c in commands.values():
        if c["status"] in ("COMPLETED", "FAILED"):
            continue
        age = (t - c["_created"]).total_seconds()
        if c["status"] in ("PENDING", "SENT") and age > RECEIPT_TIMEOUT_S:
            fail_command(c, "receipt timeout")
        elif age > COMPLETION_TIMEOUT_S:
            fail_command(c, "completion timeout")


def dispatch(vehicle_id):
    """Commands for one vehicle; re-delivered (SENT) until the car ACKs RECEIVED."""
    expire_commands()
    out = []
    for c in commands.values():
        if c["vehicle_id"] == vehicle_id and c["status"] in ("PENDING", "SENT"):
            c["status"] = "SENT"
            c["_times"].setdefault("dispatched", now())
            out.append(public(c))
    return out


def apply_ack(command_id, ack):
    expire_commands()
    c = commands.get(command_id)
    if c is None or c["vehicle_id"] != ack.vehicle_id:
        raise HTTPException(404, "unknown command")

    # Retransmission: the same ACK status was already accepted (E02)
    body = ack.model_dump()
    acks = c.setdefault("_acks", {})
    if ack.status in acks:
        if acks[ack.status] == body:
            return  # exact duplicate: OK, nothing changes
        raise HTTPException(409, "conflicting duplicate ACK")

    # New ACK: only these transitions are legal (E01)
    allowed_from = {"RECEIVED": ("SENT",),
                    "COMPLETED": ("RECEIVED",),
                    "FAILED": ("SENT", "RECEIVED")}
    if c["status"] not in allowed_from[ack.status]:
        raise HTTPException(409, "invalid transition")

    acks[ack.status] = body
    c["_times"][ack.status.lower()] = now()
    if ack.status == "FAILED":
        fail_command(c, ack.reason or "vehicle execution error")
        return
    c["status"] = ack.status
    if ack.status == "COMPLETED":
        update_control(c)
    verb = "received" if ack.status == "RECEIVED" else f"{c['action']} completed"
    add_event(f"COMMAND_{ack.status}", c["vehicle_id"], verb, command_id)
