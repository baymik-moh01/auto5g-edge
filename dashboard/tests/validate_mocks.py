"""Validation des mocks : python3 tests/validate_mocks.py  (code retour 0 = OK)."""
import json, re, sys, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "mocks"
MS = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")
errs = []
def check(c, m):
    if not c: errs.append(m)
for name in ("normal", "conflict", "slowdown"):
    fr = json.load(open(D / f"{name}.json"))["frames"]
    last = {}
    for i, f in enumerate(fr):
        for v in f["vehicles"]["vehicles"]:
            tag = f"{name}[{i}] {v['vehicle_id']}"
            check(MS.match(v["last_update"]), f"{tag}: timestamp sans millisecondes")
            check(last.get(v["vehicle_id"]) != v["last_update"], f"{tag}: last_update inchangé")
            last[v["vehicle_id"]] = v["last_update"]
            check(0 <= v["x"] <= 200 and 0 <= v["y"] <= 200, f"{tag}: hors carte")
            if v["x"] >= 200 or v["y"] >= 200:
                check(v["speed_mps"] == 0 and v["status"] == "STOPPED", f"{tag}: pas arrêté à la limite")
        ev = f["events"]["events"]
        check(len(ev) <= 100 and [e["timestamp"] for e in ev] == sorted(e["timestamp"] for e in ev), f"{name}[{i}]: événements non chronologiques")
print("OK" if not errs else "\n".join(errs)); sys.exit(1 if errs else 0)
