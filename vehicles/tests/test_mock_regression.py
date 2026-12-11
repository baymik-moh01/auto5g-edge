"""Tests de regression du mock (revue PR #5). Completent test_pr5_contract.py.

Horloge et heure simulees : on controle le temps sans attendre.
"""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import mock_api


@pytest.fixture
def client(monkeypatch):
    clock = SimpleNamespace(value=0.0)
    monkeypatch.setattr(mock_api, "time", SimpleNamespace(monotonic=lambda: clock.value))
    base = datetime(2026, 12, 5, tzinfo=timezone.utc)
    monkeypatch.setattr(
        mock_api, "now_iso",
        lambda: (base + timedelta(seconds=clock.value)).isoformat().replace("+00:00", "Z"))
    with TestClient(mock_api.app) as c:
        c.post("/mock/reset")
        yield c, clock


def pos(seq=0, x=45.0, ts="2026-12-05T00:00:00Z"):
    return {"vehicle_id": "CAR-01", "sequence": seq, "timestamp": ts, "x": x, "y": 100.0,
            "speed_mps": 10.0, "direction": "EAST", "battery": 85, "status": "MOVING"}


def snap(c):
    return c.get("/vehicles").json()["vehicles"][0]


def new_cmd(c):
    return c.post("/mock/commands", json={"vehicle_id": "CAR-01", "action": "SLOW_DOWN"}).json()["command_id"]


def ack(c, cid, status, speed=10.0):
    return c.post(f"/commands/{cid}/ack", json={
        "vehicle_id": "CAR-01", "status": status, "speed_mps": speed,
        "timestamp": "2026-12-05T00:00:00Z"})


def test_late_received_ack_after_receipt_timeout_is_409(client):
    c, clock = client
    cid = new_cmd(c)
    c.get("/vehicles/CAR-01/commands")
    clock.value = 6.0
    assert ack(c, cid, "RECEIVED").status_code == 409
    assert mock_api.state.commands[cid]["status"] == "FAILED"


def test_timeout_emits_command_failed_event_once(client):
    c, clock = client
    cid = new_cmd(c)
    clock.value = 6.0
    c.get("/vehicles/CAR-01/commands")
    c.get("/vehicles/CAR-01/commands")           # une 2e consultation ne doit pas dupliquer
    failed = [e for e in c.get("/events").json()["events"] if e["type"] == "COMMAND_FAILED"]
    assert len(failed) == 1 and failed[0]["command_id"] == cid


def test_receipt_ack_just_before_deadline_is_accepted(client):
    c, clock = client
    cid = new_cmd(c)
    c.get("/vehicles/CAR-01/commands")
    clock.value = 4.9
    assert ack(c, cid, "RECEIVED").status_code == 200


def test_completion_just_before_deadline_is_accepted(client):
    c, clock = client
    cid = new_cmd(c)
    c.get("/vehicles/CAR-01/commands")
    clock.value = 4.0
    assert ack(c, cid, "RECEIVED").status_code == 200
    clock.value = 14.9
    assert ack(c, cid, "COMPLETED", speed=3.0).status_code == 200
    assert mock_api.state.commands[cid]["status"] == "COMPLETED"


def test_last_update_advances_with_new_valid_sample(client):
    c, clock = client
    c.post("/safety/position", json=pos(seq=0))
    first = snap(c)["last_update"]
    clock.value = 3.0
    c.post("/safety/position", json=pos(seq=1))
    assert snap(c)["last_update"] != first
    assert snap(c)["last_update"] == "2026-12-05T00:00:03Z"


def test_older_vehicle_timestamp_does_not_replace_display_but_keeps_stream_active(client):
    c, clock = client
    c.post("/safety/position", json=pos(x=60.0, ts="2026-12-05T00:00:05Z"))
    clock.value = 1.0
    c.post("/telemetry", json=pos(x=10.0, ts="2026-12-05T00:00:01Z"))   # plus ancien
    s = snap(c)
    assert s["x"] == 60.0
    assert s["telemetry_active"] is True


def test_timestamp_without_timezone_is_accepted(client):
    c, _ = client
    assert c.post("/safety/position", json=pos(ts="2026-12-05T00:00:00")).status_code == 200
    assert snap(c)["x"] == 45.0
