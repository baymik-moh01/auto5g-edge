"""Command lifecycle: PENDING -> SENT -> RECEIVED -> COMPLETED, FAILED on error/timeout."""
from fastapi import HTTPException

from .store import (ACTIVE_STATUSES, COMPLETION_TIMEOUT_S, RECEIPT_TIMEOUT_S,
                    TARGET_SPEED, add_event, commands, iso, now)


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
        "created_at": iso(t), "_created": t,
    }
    add_event("COMMAND_CREATED", vehicle_id, f"{action} created", cid)


def fail_command(c, reason):
    c["status"] = "FAILED"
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
            out.append(public(c))
    return out


def apply_ack(command_id, ack):
    expire_commands()
    c = commands.get(command_id)
    if c is None or c["vehicle_id"] != ack.vehicle_id:
        raise HTTPException(404, "unknown command")
    cur = c["status"]

    if ack.status == "RECEIVED":
        if cur in ("PENDING", "FAILED"):
            raise HTTPException(409, "invalid transition")
        if cur == "SENT":
            c["status"] = "RECEIVED"
            add_event("COMMAND_RECEIVED", c["vehicle_id"], "received", command_id)
        # RECEIVED/COMPLETED already: duplicate ACK, idempotent

    elif ack.status == "COMPLETED":
        if cur in ("PENDING", "FAILED"):
            raise HTTPException(409, "invalid transition")
        if cur == "SENT":
            add_event("COMMAND_RECEIVED", c["vehicle_id"], "received", command_id)
        if cur != "COMPLETED":
            c["status"] = "COMPLETED"
            add_event("COMMAND_COMPLETED", c["vehicle_id"],
                      f"{c['action']} completed", command_id)

    else:  # FAILED
        if cur in ("PENDING", "COMPLETED"):
            raise HTTPException(409, "invalid transition")
        if cur != "FAILED":
            fail_command(c, ack.reason or "vehicle execution error")
