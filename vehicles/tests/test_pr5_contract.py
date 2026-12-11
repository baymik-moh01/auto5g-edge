from types import SimpleNamespace
from datetime import datetime, timezone, timedelta

import pytest
from fastapi.testclient import TestClient

import mock_api


@pytest.fixture
def client(monkeypatch):
    clock = SimpleNamespace(value=0.0)

    monkeypatch.setattr(
        mock_api,
        "time",
        SimpleNamespace(monotonic=lambda: clock.value)
    )

    base = datetime(2026, 12, 5, tzinfo=timezone.utc)

    monkeypatch.setattr(
        mock_api,
        "now_iso",
        lambda: (
            base + timedelta(seconds=clock.value)
        ).isoformat().replace("+00:00", "Z")
    )

    with TestClient(mock_api.app) as c:
        c.post("/mock/reset")
        yield c, clock


def position(seq=0, x=45.0):
    return {
        "vehicle_id": "CAR-01",
        "sequence": seq,
        "timestamp": "2026-12-05T00:00:00Z",
        "x": x,
        "y": 100.0,
        "speed_mps": 10.0,
        "direction": "EAST",
        "battery": 85,
        "status": "MOVING"
    }


def snapshot(c):
    return c.get("/vehicles").json()["vehicles"][0]


def new_command(c):
    response = c.post(
        "/mock/commands",
        json={
            "vehicle_id": "CAR-01",
            "action": "SLOW_DOWN"
        }
    )
    assert response.status_code == 200
    return response.json()["command_id"]


def ack(c, cid, status, speed=10.0):
    return c.post(
        f"/commands/{cid}/ack",
        json={
            "vehicle_id": "CAR-01",
            "status": status,
            "speed_mps": speed,
            "timestamp": "2026-12-05T00:00:00Z"
        }
    )


def test_duplicate_does_not_refresh_activity(client):
    c, clock = client

    c.post("/safety/position", json=position(seq=5))

    clock.value = 3.0

    assert snapshot(c)["safety_active"] is False

    c.post("/safety/position", json=position(seq=5))

    assert snapshot(c)["safety_active"] is False, (
        "Duplicate sample incorrectly refreshes activity"
    )


def test_old_sequence_does_not_refresh_activity(client):
    c, clock = client

    c.post("/safety/position", json=position(seq=5))

    clock.value = 3.0

    c.post("/safety/position", json=position(seq=3))

    assert snapshot(c)["safety_active"] is False, (
        "Out-of-order sample incorrectly refreshes activity"
    )


def test_dashboard_uses_newest_stream(client):
    c, clock = client

    c.post(
        "/safety/position",
        json=position(x=45.0)
    )

    clock.value = 1.0

    c.post(
        "/telemetry",
        json=position(x=85.0)
    )

    assert snapshot(c)["x"] == 85.0, (
        "Dashboard displays older safety position"
    )


def test_last_update_is_stable_without_new_sample(client):
    c, clock = client

    c.post("/telemetry", json=position())

    first = snapshot(c)["last_update"]

    clock.value = 3.0

    second = snapshot(c)["last_update"]

    assert first == second, (
        "last_update changes without a new sample"
    )


def test_command_receipt_timeout(client):
    c, clock = client

    cid = new_command(c)

    commands = c.get(
        "/vehicles/CAR-01/commands"
    ).json()["commands"]

    assert len(commands) == 1

    clock.value = 6.0

    commands = c.get(
        "/vehicles/CAR-01/commands"
    ).json()["commands"]

    assert commands == [], (
        "Expired command is still delivered"
    )

    assert mock_api.state.commands[cid]["status"] == "FAILED"


def test_command_completion_timeout(client):
    c, clock = client

    cid = new_command(c)

    c.get("/vehicles/CAR-01/commands")

    clock.value = 1.0

    assert ack(c, cid, "RECEIVED").status_code == 200

    clock.value = 16.0

    response = ack(c, cid, "COMPLETED", speed=3.0)

    assert response.status_code == 409, (
        "Completion accepted after the server deadline"
    )

    assert mock_api.state.commands[cid]["status"] == "FAILED"
