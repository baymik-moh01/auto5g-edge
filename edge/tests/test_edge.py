"""Integration and regression tests for the Edge server (contracts/api.md)."""
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from edge.app.main import app
from edge.app.services import store

client = TestClient(app)
TS = "2026-12-01T10:00:00Z"


@pytest.fixture(autouse=True)
def reset_state():
    """The server keeps state in memory: start every test empty."""
    store.state.clear()
    store.commands.clear()
    store.events.clear()


seq = iter(range(1, 10_000))


def send(vid, x, y, direction, path="/safety/position", ts=TS, n=None):
    return client.post(path, json={
        "vehicle_id": vid, "sequence": next(seq) if n is None else n,
        "timestamp": ts, "x": x, "y": y, "speed_mps": 10,
        "direction": direction, "battery": 90, "status": "MOVING"})


def conflict(car2_y=60):
    send("CAR-02", 100, car2_y, "NORTH")
    send("CAR-01", 60, 100, "EAST")


def poll():
    return client.get("/vehicles/CAR-01/commands").json()["commands"]


def ack(cid, status, speed=3, vid="CAR-01"):
    return client.post(f"/commands/{cid}/ack", json={
        "vehicle_id": vid, "status": status, "speed_mps": speed,
        "timestamp": TS}).status_code


def age(cid, seconds):
    """Pretend a command is older, so tests don't have to sleep."""
    store.commands[cid]["_created"] -= timedelta(seconds=seconds)


def run(cid):
    poll()
    assert ack(cid, "RECEIVED") == 200
    assert ack(cid, "COMPLETED") == 200


def actions():
    return [c["action"] for c in store.commands.values()]


def test_collision_slow_down_then_resume():
    conflict()
    assert actions() == ["SLOW_DOWN"]
    run("CMD-001")
    conflict(car2_y=120)
    assert actions() == ["SLOW_DOWN", "RESUME"]


def test_stale_positions_ignored():
    send("CAR-02", 100, 60, "NORTH")
    store.state["CAR-02"]["rx"]["safety"] -= timedelta(seconds=3)
    send("CAR-01", 60, 100, "EAST")
    assert actions() == []


def test_wrong_vehicle_ack():
    conflict()
    poll()
    assert ack("CMD-001", "RECEIVED", vid="CAR-02") == 404


def test_e01_completed_before_received():
    conflict()
    poll()
    assert ack("CMD-001", "COMPLETED") == 409


def test_e02_duplicate_acks():
    conflict()
    run("CMD-001")
    assert ack("CMD-001", "RECEIVED") == 200
    assert ack("CMD-001", "RECEIVED", speed=5) == 409
    assert ack("CMD-001", "COMPLETED", speed=4) == 409


def test_e03_timestamps():
    conflict()
    poll()
    first = store.commands["CMD-001"]["_times"]["dispatched"]
    run("CMD-001")
    times = store.commands["CMD-001"]["_times"]
    assert times["dispatched"] == first
    assert first <= times["received"] <= times["completed"]


def test_e04_failed_slow_down_is_reissued():
    conflict()
    age("CMD-001", 6)
    conflict()
    assert actions() == ["SLOW_DOWN", "SLOW_DOWN"]


def test_e04_failed_resume_is_retried():
    conflict()
    run("CMD-001")
    conflict(car2_y=120)
    age("CMD-002", 6)
    conflict(car2_y=125)
    assert actions() == ["SLOW_DOWN", "RESUME", "RESUME"]


def test_e05_no_false_collision():
    send("CAR-02", 100, 60, "NORTH")
    send("CAR-01", 60, 20, "EAST")
    assert actions() == []


def test_e06_older_sample_does_not_overwrite():
    send("CAR-01", 50, 100, "EAST", path="/telemetry", ts="2026-12-01T10:00:05Z")
    send("CAR-01", 40, 100, "EAST", ts="2026-12-01T10:00:01Z")
    car = client.get("/vehicles").json()["vehicles"][0]
    assert car["x"] == 50
    assert car["safety_active"] and car["telemetry_active"]


@pytest.mark.parametrize("seconds,received", [(6, False), (16, True)])
def test_e07_expired_command_shown_as_failed(seconds, received):
    conflict()
    if received:
        poll()
        ack("CMD-001", "RECEIVED")
    age("CMD-001", seconds)
    car = next(v for v in client.get("/vehicles").json()["vehicles"]
               if v["vehicle_id"] == "CAR-01")
    assert car["last_command"]["status"] == "FAILED"


def test_e08_public_timestamp_precision():
    import re

    pattern = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z"

    conflict()
    command = poll()[0]

    assert re.fullmatch(pattern, command["created_at"])

    assert ack("CMD-001", "RECEIVED") == 200
    assert ack("CMD-001", "COMPLETED") == 200

    events = client.get("/events").json()["events"]

    assert events
    for event in events:
        assert re.fullmatch(pattern, event["timestamp"])
