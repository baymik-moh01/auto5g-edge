"""Collision rule from contracts/simulation.md (laboratory rule only)."""
from .commands import create_command, has_active
from .store import STALE_S, now, state

LANE_TOL_M = 2.0  # max sideways offset from the road through (100,100)


def fresh_safety(v):
    rx = v["rx"].get("safety")
    return rx is not None and (now() - rx).total_seconds() <= STALE_S


def remaining(s):
    """Distance left before the conflict point (100,100); <= 0 means already passed."""
    return {"EAST": 100 - s.x, "WEST": s.x - 100,
            "NORTH": 100 - s.y, "SOUTH": s.y - 100}[s.direction]


def paths_cross(sa, sb):
    """True if both cars drive on roads through (100,100) that cross each other."""
    def axis(s):
        if s.direction in ("EAST", "WEST"):
            return "x" if abs(s.y - 100) <= LANE_TOL_M else None
        return "y" if abs(s.x - 100) <= LANE_TOL_M else None

    return {axis(sa), axis(sb)} == {"x", "y"}


def evaluate_risk():
    a, b = state.get("CAR-01"), state.get("CAR-02")
    if not a or not b or not fresh_safety(a) or not fresh_safety(b):
        return  # ignore stale positions
    if has_active("CAR-01"):
        return  # avoid repeated active commands
    sa, sb = a["safety_sample"], b["safety_sample"]
    da, db = remaining(sa), remaining(sb)

    if db <= 0 and (a["slowed"] or a.get("maybe_slowed")):
        create_command("CAR-01", "RESUME")  # CAR-02 cleared the conflict point
        return
    if a["slowed"]:
        return

    if paths_cross(sa, sb) and da > 0 and db > 0 and sa.speed_mps > 0 and sb.speed_mps > 0:  # zero speed safe
        ta, tb = da / sa.speed_mps, db / sb.speed_mps
        if ta <= 5 and tb <= 5 and abs(ta - tb) < 2:
            create_command("CAR-01", "SLOW_DOWN",
                           f"Conflict predicted (t1={ta:.1f}s, t2={tb:.1f}s)")
