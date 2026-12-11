"""Agent complet contre le mock, via un vrai serveur HTTP local (sans 5G)."""
import socket
import threading
import time

import pytest
import requests
import uvicorn

import agent as agent_mod
from agent import VehicleAgent
from mock_api import app, state
from simulator import DEFAULT_VEHICLES, Vehicle


@pytest.fixture(scope="module")
def server():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    t = threading.Thread(target=srv.run, daemon=True)
    t.start()
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            if requests.get(url + "/health", timeout=0.2).status_code == 200:
                break
        except requests.RequestException:
            time.sleep(0.05)
    yield url
    srv.should_exit = True
    t.join(timeout=3)


@pytest.fixture()
def running(server, monkeypatch):
    # Rythme accelere pour que les tests restent courts.
    monkeypatch.setattr(agent_mod, "POSITION_PERIOD_S", 0.1)
    monkeypatch.setattr(agent_mod, "POLL_PERIOD_S", 0.05)
    requests.post(server + "/mock/reset")
    veh = Vehicle(DEFAULT_VEHICLES["CAR-01"])
    ag = VehicleAgent(veh, server)
    ag.start()
    yield server, veh, ag
    ag.stop()


def wait_for(cond, timeout=8.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


def test_both_streams_reach_edge_with_increasing_sequences(running):
    url, veh, ag = running
    assert wait_for(lambda: ag.stats["telemetry_ok"] >= 3 and ag.stats["safety_ok"] >= 3)
    v = requests.get(url + "/vehicles").json()["vehicles"][0]
    assert v["vehicle_id"] == "CAR-01"
    assert v["safety_active"] and v["telemetry_active"]
    assert state.last_seq[("CAR-01", "safety")] >= 2
    assert state.last_seq[("CAR-01", "telemetry")] >= 2


def test_slow_down_command_executed_and_acked(running):
    url, veh, ag = running
    assert wait_for(lambda: ag.stats["safety_ok"] >= 1)
    cid = requests.post(url + "/mock/commands",
                        json={"vehicle_id": "CAR-01", "action": "SLOW_DOWN"}).json()["command_id"]
    assert wait_for(lambda: state.commands[cid]["status"] == "COMPLETED")
    assert veh.speed == pytest.approx(3.0)           # vitesse REELLEMENT changee
    types = [e["type"] for e in requests.get(url + "/events").json()["events"]]
    assert types == ["COMMAND_CREATED", "COMMAND_RECEIVED", "COMMAND_COMPLETED"]
    # Le vehicule a rapporte SLOWING pendant la decceleration puis MOVING a 3 m/s.
    assert requests.get(url + "/vehicles").json()["vehicles"][0]["speed_mps"] <= 3.5


def test_redelivered_command_not_executed_twice(running):
    url, veh, ag = running
    cid = requests.post(url + "/mock/commands",
                        json={"vehicle_id": "CAR-01", "action": "SLOW_DOWN"}).json()["command_id"]
    assert wait_for(lambda: state.commands[cid]["status"] == "COMPLETED")
    # Edge re-livre la meme commande (ex: RECEIVED perdu) : pas de re-execution.
    with state.lock:
        state.commands[cid]["status"] = "SENT"
        state.commands[cid]["acked"].clear()
    v_resume = requests.post(url + "/mock/commands",
                             json={"vehicle_id": "CAR-01", "action": "RESUME"}).json()["command_id"]
    assert wait_for(lambda: state.commands[v_resume]["status"] == "COMPLETED")
    time.sleep(0.4)
    assert veh.speed == pytest.approx(10.0)          # le SLOW_DOWN rejoue n'a pas repris le dessus
    assert ag.stats["commands_received"] == 2


def test_unreachable_edge_is_reported_not_crashing():
    veh = Vehicle(DEFAULT_VEHICLES["CAR-02"])
    ag = VehicleAgent(veh, "http://127.0.0.1:9")     # port ferme
    ag._send_position("safety")
    ag._poll_commands()
    assert ag.stats["safety_err"] == 1 and ag.stats["safety_ok"] == 0
