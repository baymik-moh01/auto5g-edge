import pytest
from fastapi.testclient import TestClient

from mock_api import app


@pytest.fixture()
def client():
    c = TestClient(app)
    c.post("/mock/reset")
    return c


def pos(seq=0, vid="CAR-01", **over):
    p = {"vehicle_id": vid, "sequence": seq, "timestamp": "2026-12-01T10:00:00Z",
         "x": 45.0, "y": 100.0, "speed_mps": 10.0, "direction": "EAST",
         "battery": 85, "status": "MOVING"}
    p.update(over)
    return p


def ack(status, vid="CAR-01", speed=10.0, **extra):
    return {"vehicle_id": vid, "status": status, "speed_mps": speed,
            "timestamp": "2026-12-01T10:00:03Z", **extra}


def new_cmd(client, action="SLOW_DOWN", vid="CAR-01"):
    return client.post("/mock/commands", json={"vehicle_id": vid, "action": action}).json()["command_id"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["/telemetry", "/safety/position"])
def test_valid_position_accepted(client, path):
    r = client.post(path, json=pos())
    assert r.status_code == 200 and r.json() == {"accepted": True}


@pytest.mark.parametrize("bad", [
    {"x": 250.0}, {"y": -1.0}, {"speed_mps": -5.0}, {"battery": 101},
    {"direction": "UP"}, {"status": "FLYING"}, {"sequence": -1}, {"timestamp": "pas-une-date"},
])
def test_malformed_position_422(client, bad):
    assert client.post("/telemetry", json=pos(**bad)).status_code == 422


def test_missing_field_422(client):
    p = pos()
    del p["battery"]
    assert client.post("/safety/position", json=p).status_code == 422


def test_unknown_vehicle_404(client):
    assert client.post("/telemetry", json=pos(vid="CAR-99")).status_code == 404
    assert client.get("/vehicles/CAR-99/commands").status_code == 404


def test_out_of_order_sample_does_not_overwrite(client):
    client.post("/safety/position", json=pos(seq=5, x=60.0))
    r = client.post("/safety/position", json=pos(seq=3, x=10.0))
    assert r.status_code == 200 and r.json()["accepted"] is True
    assert client.get("/vehicles").json()["vehicles"][0]["x"] == 60.0


def test_vehicles_empty_before_first_sample(client):
    assert client.get("/vehicles").json() == {"vehicles": []}


def test_vehicle_snapshot_and_activity_flags(client):
    client.post("/safety/position", json=pos())
    v = client.get("/vehicles").json()["vehicles"][0]
    assert v["safety_active"] is True and v["telemetry_active"] is False
    assert v["last_command"] is None


def test_commands_empty_list_when_none(client):
    assert client.get("/vehicles/CAR-01/commands").json() == {"commands": []}


def test_command_only_delivered_to_assigned_vehicle(client):
    new_cmd(client, vid="CAR-01")
    assert client.get("/vehicles/CAR-02/commands").json() == {"commands": []}
    cmds = client.get("/vehicles/CAR-01/commands").json()["commands"]
    assert len(cmds) == 1 and cmds[0]["status"] == "SENT" and cmds[0]["target_speed_mps"] == 3.0


def test_command_redelivered_until_received(client):
    cid = new_cmd(client)
    for _ in range(3):
        assert len(client.get("/vehicles/CAR-01/commands").json()["commands"]) == 1
    client.post(f"/commands/{cid}/ack", json=ack("RECEIVED"))
    assert client.get("/vehicles/CAR-01/commands").json() == {"commands": []}


def test_full_lifecycle_and_events(client):
    cid = new_cmd(client)
    client.get("/vehicles/CAR-01/commands")
    assert client.post(f"/commands/{cid}/ack", json=ack("RECEIVED")).status_code == 200
    assert client.post(f"/commands/{cid}/ack", json=ack("COMPLETED", speed=3.0)).status_code == 200
    types = [e["type"] for e in client.get("/events").json()["events"]]
    assert types == ["COMMAND_CREATED", "COMMAND_RECEIVED", "COMMAND_COMPLETED"]


def test_duplicate_ack_idempotent_even_after_later_transition(client):
    cid = new_cmd(client)
    client.get("/vehicles/CAR-01/commands")
    client.post(f"/commands/{cid}/ack", json=ack("RECEIVED"))
    client.post(f"/commands/{cid}/ack", json=ack("COMPLETED", speed=3.0))
    assert client.post(f"/commands/{cid}/ack", json=ack("RECEIVED")).status_code == 200
    assert client.post(f"/commands/{cid}/ack", json=ack("COMPLETED", speed=3.0)).status_code == 200


def test_completed_before_received_is_409(client):
    cid = new_cmd(client)
    client.get("/vehicles/CAR-01/commands")
    assert client.post(f"/commands/{cid}/ack", json=ack("COMPLETED")).status_code == 409


def test_terminal_state_cannot_regress(client):
    cid = new_cmd(client)
    client.get("/vehicles/CAR-01/commands")
    client.post(f"/commands/{cid}/ack", json=ack("RECEIVED"))
    client.post(f"/commands/{cid}/ack", json=ack("FAILED", reason="boom"))
    assert client.post(f"/commands/{cid}/ack", json=ack("COMPLETED")).status_code == 409


def test_wrong_vehicle_ack_404(client):
    cid = new_cmd(client, vid="CAR-01")
    assert client.post(f"/commands/{cid}/ack", json=ack("RECEIVED", vid="CAR-02")).status_code == 404


def test_unknown_command_404(client):
    assert client.post("/commands/CMD-999/ack", json=ack("RECEIVED")).status_code == 404
