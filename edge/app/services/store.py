"""In-memory state + constants (contracts/api.md, simulation.md). Resets on restart."""
from datetime import datetime, timezone

KNOWN_VEHICLES = {"CAR-01", "CAR-02"}
TARGET_SPEED = {"STOP": 0.0, "SLOW_DOWN": 3.0, "RESUME": 10.0}
ACTIVE_STATUSES = ("PENDING", "SENT", "RECEIVED")
STALE_S = 2.0             # stream activity / stale threshold
RECEIPT_TIMEOUT_S = 5.0   # from command creation
COMPLETION_TIMEOUT_S = 15.0

state = {}     # vehicle_id -> dict
commands = {}  # command_id -> dict (keys starting with "_" are private)
events = []    # newest last, max 100
_event_counter = 0


def now():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def add_event(etype, vehicle_id, message, command_id=None):
    global _event_counter
    _event_counter += 1
    events.append({
        "event_id": f"EV-{_event_counter:03d}", "timestamp": iso(now()),
        "type": etype, "vehicle_id": vehicle_id,
        "command_id": command_id, "message": message,
    })
    del events[:-100]
