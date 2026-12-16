"""Position ingestion (both streams) and the dashboard snapshot."""
from datetime import timezone

from fastapi import HTTPException

from .commands import expire_commands
from .risk import evaluate_risk
from .store import KNOWN_VEHICLES, STALE_S, commands, iso, now, state


def ingest(stream, s):
    if s.vehicle_id not in KNOWN_VEHICLES:
        raise HTTPException(404, "unknown vehicle")
    t = now()
    v = state.setdefault(s.vehicle_id, {
        "seq": {}, "rx": {}, "sample": None, "update": None,
        "safety_sample": None, "slowed": False})
    if s.sequence <= v["seq"].get(stream, -1):
        return {"accepted": True}  # duplicate / out of order: ok, no overwrite
    v["seq"][stream] = s.sequence
    v["rx"][stream] = t            # freshness tracked per stream, on Edge clock
    # Display the sample with the newest vehicle timestamp, from either stream
    ts = s.timestamp if s.timestamp.tzinfo else s.timestamp.replace(tzinfo=timezone.utc)
    if v.get("ts") is None or ts >= v["ts"]:
        v["ts"], v["sample"], v["update"] = ts, s, t
    if stream == "safety":
        v["safety_sample"] = s
        expire_commands()
        evaluate_risk()
    return {"accepted": True}


def snapshot():
    expire_commands()
    t = now()
    out = []
    for vid, v in state.items():
        s = v["sample"]
        if s is None:
            continue
        last = next((c for c in reversed(commands.values())
                     if c["vehicle_id"] == vid), None)

        def active(stream):
            rx = v["rx"].get(stream)
            return rx is not None and (t - rx).total_seconds() <= STALE_S

        out.append({
            "vehicle_id": vid, "x": s.x, "y": s.y, "speed_mps": s.speed_mps,
            "direction": s.direction, "battery": s.battery, "status": s.status,
            "safety_active": active("safety"),
            "telemetry_active": active("telemetry"),
            "last_update": iso(v["update"]),
            "last_command": None if last is None else {
                "command_id": last["command_id"], "action": last["action"],
                "status": last["status"]},
        })
    return out
