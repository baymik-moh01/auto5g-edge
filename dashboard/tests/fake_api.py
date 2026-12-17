"""API Edge FACTICE pour valider le dashboard sans backend : python3 tests/fake_api.py [port]
Sert dashboard/ + /vehicles + /events. Modes : curl localhost:PORT/_mode/<mode>
  ok | risk (risque + commande SENT) | risk_done (risque + commande COMPLETED) | risk_nocmd (risque sans commande)
  empty (snapshot vide, 200) | down (503) | slow (réponses à 1,2 s)
Compteur de concurrence : curl localhost:PORT/_stats  (max_concurrent doit rester à 1 par endpoint)"""
import json, sys, os, time, threading, datetime as dt
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
T0, MODE, LOCK = time.time(), {"m": "ok"}, threading.Lock()
CUR, MAXC = {}, {}
def ts():
    d = dt.datetime.now(dt.timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"
def vehicles():
    p = round(20 + 10 * min((time.time() - T0) % 20, 18), 1)
    cmd = None
    if MODE["m"] in ("risk", "risk_done"):
        cmd = dict(command_id="CMD-001", action="SLOW_DOWN", status="COMPLETED" if MODE["m"] == "risk_done" else "SENT")
    b = dict(battery=85, safety_active=True, telemetry_active=True, last_update=ts())
    return [dict(vehicle_id="CAR-01", x=p, y=100.0, speed_mps=10.0, direction="EAST", status="MOVING", last_command=cmd, **b),
            dict(vehicle_id="CAR-02", x=100.0, y=p, speed_mps=10.0, direction="NORTH", status="MOVING", last_command=None, **b)]
def events():
    m, t = MODE["m"], ts()
    if m not in ("risk", "risk_done", "risk_nocmd"): return []
    ev = [dict(event_id="EV-001", timestamp=t, type="COLLISION_RISK", vehicle_id="CAR-01", command_id=None if m == "risk_nocmd" else "CMD-001", message="Conflict predicted")]
    if m == "risk_done": ev.append(dict(event_id="EV-002", timestamp=t, type="COMMAND_COMPLETED", vehicle_id="CAR-01", command_id="CMD-001", message="Target speed reached"))
    return ev
class H(SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(s, *a): pass
    def send_json(s, code, obj):
        b = json.dumps(obj).encode(); s.send_response(code)
        s.send_header("Content-Type", "application/json"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        path = s.path.split("?")[0]
        if path.startswith("/_mode/"): MODE["m"] = path[7:]; return s.send_json(200, {"mode": MODE["m"]})
        if path == "/_stats": return s.send_json(200, {"max_concurrent": MAXC})
        if path in ("/vehicles", "/events"):
            with LOCK: CUR[path] = CUR.get(path, 0) + 1; MAXC[path] = max(MAXC.get(path, 0), CUR[path])
            try:
                if MODE["m"] == "slow": time.sleep(1.2)
                if MODE["m"] == "down": return s.send_json(503, {"error": "down"})
                if MODE["m"] == "empty": return s.send_json(200, {"vehicles": []} if path == "/vehicles" else {"events": []})
                return s.send_json(200, {"vehicles": vehicles()} if path == "/vehicles" else {"events": events()})
            finally:
                with LOCK: CUR[path] -= 1
        return super().do_GET()
if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Fake API sur http://localhost:{port}/"); ThreadingHTTPServer(("", port), H).serve_forever()
