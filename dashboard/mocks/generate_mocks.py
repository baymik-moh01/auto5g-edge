"""Génère mocks/normal|conflict|slowdown.json (données SYNTHÉTIQUES, schéma exact de GET /vehicles et GET /events)."""
import json, datetime as dt
T0 = dt.datetime(2026, 12, 1, 10, 0, 0, tzinfo=dt.timezone.utc)
def iso(t):  # millisecondes conservées (pas de timestamps dupliqués à 500 ms)
    d = T0 + dt.timedelta(seconds=t)
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"
DT, N = 0.5, 41  # 20 s, une image par 500 ms

def scenario(name):
    frames, evs, cmd = [], [], None
    c1x, v1, c2y, v2 = 20.0, 10.0, 20.0, (4.0 if name == "normal" else 10.0)
    risk_t, recv_t = 2.0, 2.5
    for i in range(N):
        t = i * DT
        if name != "normal":
            if abs(t - risk_t) < 1e-9:
                evs.append(dict(event_id="EV-001", timestamp=iso(t), type="COLLISION_RISK", vehicle_id="CAR-01", command_id="CMD-001" if name == "slowdown" else None, message="Conflict predicted"))
                if name == "slowdown":
                    cmd = dict(command_id="CMD-001", action="SLOW_DOWN", status="SENT")
                    evs.append(dict(event_id="EV-002", timestamp=iso(t), type="COMMAND_CREATED", vehicle_id="CAR-01", command_id="CMD-001", message="SLOW_DOWN created"))
            if name == "slowdown":
                if abs(t - recv_t) < 1e-9:
                    cmd["status"] = "RECEIVED"
                    evs.append(dict(event_id="EV-003", timestamp=iso(t), type="COMMAND_RECEIVED", vehicle_id="CAR-01", command_id="CMD-001", message="Receipt acknowledged"))
                if t > recv_t and v1 > 3.0:
                    v1 = max(3.0, v1 - 4.7 * DT)
                    if v1 == 3.0:
                        cmd["status"] = "COMPLETED"
                        evs.append(dict(event_id="EV-004", timestamp=iso(t), type="COMMAND_COMPLETED", vehicle_id="CAR-01", command_id="CMD-001", message="Target speed reached"))
        if i:
            c1x = min(200.0, c1x + v1 * DT); c2y = min(200.0, c2y + v2 * DT)
            if c1x >= 200.0: v1 = 0.0   # arrêt à la limite de la carte
            if c2y >= 200.0: v2 = 0.0
        s1 = "SLOWING" if (cmd and cmd["status"] != "COMPLETED") else "MOVING"
        if c1x >= 200.0: s1 = "STOPPED"
        base = dict(battery=85, safety_active=True, telemetry_active=True, last_update=iso(t))
        veh = [dict(vehicle_id="CAR-01", x=round(c1x, 1), y=100.0, speed_mps=round(v1, 2), direction="EAST", status=s1, last_command=cmd and dict(cmd), **base),
               dict(vehicle_id="CAR-02", x=100.0, y=round(c2y, 1), speed_mps=v2, direction="NORTH", status="STOPPED" if c2y >= 200.0 else "MOVING", last_command=None, **base)]
        frames.append(dict(vehicles=dict(vehicles=veh), events=dict(events=[dict(e) for e in evs])))
    return dict(_synthetic=True, frames=frames)

for n in ("normal", "conflict", "slowdown"):
    json.dump(scenario(n), open(f"{n}.json", "w"), separators=(",", ":"))
    print("écrit", n)
