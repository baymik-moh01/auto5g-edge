"""Regression revue PR #5 (B08) : coherence des ACK.

- Le vehicule renvoie EXACTEMENT le meme corps lors des retries d'un ACK.
- Le mock accepte un doublon identique (200) et rejette un doublon contradictoire (409).
"""
import time
from types import SimpleNamespace

import pytest
import requests
from fastapi.testclient import TestClient

import mock_api
from agent import VehicleAgent
from simulator import DEFAULT_VEHICLES, Vehicle

CMD = {"command_id": "CMD-001", "vehicle_id": "CAR-01", "action": "SLOW_DOWN",
       "target_speed_mps": 3.0}


# ----------------------------------------------------------------- mock (409 / 200)
@pytest.fixture()
def client():
    with TestClient(mock_api.app) as c:
        c.post("/mock/reset")
        yield c


def _delivered_command(c):
    cid = c.post("/mock/commands",
                 json={"vehicle_id": "CAR-01", "action": "SLOW_DOWN"}).json()["command_id"]
    c.get("/vehicles/CAR-01/commands")                 # PENDING -> SENT
    return cid


def _ack(c, cid, status, speed=10.0, ts="2026-12-05T00:00:00Z", reason=None):
    body = {"vehicle_id": "CAR-01", "status": status, "speed_mps": speed, "timestamp": ts}
    if reason:
        body["reason"] = reason
    return c.post(f"/commands/{cid}/ack", json=body)


def test_identical_duplicate_received_ack_is_200(client):
    cid = _delivered_command(client)
    assert _ack(client, cid, "RECEIVED").status_code == 200
    assert _ack(client, cid, "RECEIVED").status_code == 200


def test_identical_duplicate_completed_ack_is_200(client):
    cid = _delivered_command(client)
    _ack(client, cid, "RECEIVED")
    assert _ack(client, cid, "COMPLETED", speed=3.0).status_code == 200
    assert _ack(client, cid, "COMPLETED", speed=3.0).status_code == 200


@pytest.mark.parametrize("change", [
    {"speed": 9.0}, {"ts": "2026-12-05T00:00:01Z"}, {"reason": "autre"}])
def test_conflicting_duplicate_received_ack_is_409(client, change):
    cid = _delivered_command(client)
    assert _ack(client, cid, "RECEIVED").status_code == 200
    assert _ack(client, cid, "RECEIVED", **change).status_code == 409
    assert mock_api.state.commands[cid]["status"] == "RECEIVED"   # etat inchange


def test_conflicting_duplicate_completed_ack_is_409(client):
    cid = _delivered_command(client)
    _ack(client, cid, "RECEIVED")
    assert _ack(client, cid, "COMPLETED", speed=3.0).status_code == 200
    assert _ack(client, cid, "COMPLETED", speed=2.0).status_code == 409
    assert mock_api.state.commands[cid]["status"] == "COMPLETED"


def test_conflicting_duplicate_after_later_transition_is_409(client):
    cid = _delivered_command(client)
    _ack(client, cid, "RECEIVED")
    _ack(client, cid, "COMPLETED", speed=3.0)
    assert _ack(client, cid, "RECEIVED", speed=5.0).status_code == 409
    assert _ack(client, cid, "RECEIVED").status_code == 200       # l'original reste idempotent


# ---------------------------------------------------- agent (meme corps aux retries)
class FakeSession:
    """Enregistre les POST ; echoue (perte reseau) les `fail_first` premiers."""
    def __init__(self, fail_first=0):
        self.calls, self.fail = [], fail_first

    def post(self, url, json=None, timeout=None):
        self.calls.append((url, dict(json)))
        if self.fail > 0:
            self.fail -= 1
            raise requests.ConnectionError("perdu")
        return SimpleNamespace(status_code=200)


def _agent(session):
    ag = VehicleAgent(Vehicle(DEFAULT_VEHICLES["CAR-01"]), "http://edge")
    ag._safety_cmd_session = session
    ag._handle_command(dict(CMD))
    return ag


def test_received_ack_retry_reuses_identical_payload():
    sess = FakeSession(fail_first=2)
    ag = _agent(sess)
    ag._flush_acks()
    time.sleep(0.02)                    # l'horloge avance : un corps reconstruit differerait
    ag.vehicle.speed = 5.0              # la vitesse change aussi entre deux essais
    ag._flush_acks()
    time.sleep(0.02)
    ag._flush_acks()
    bodies = [b for _, b in sess.calls]
    assert len(bodies) == 3 and bodies[0] == bodies[1] == bodies[2]
    assert bodies[0]["status"] == "RECEIVED"


def test_completed_ack_retry_reuses_identical_payload():
    sess = FakeSession(fail_first=1)
    ag = _agent(sess)
    ag._records["CMD-001"].received_acked = True
    ag._on_command_result_raw("CMD-001", "COMPLETED", 3.0, None)
    ag._flush_acks()
    time.sleep(0.02)
    ag._flush_acks()
    bodies = [b for _, b in sess.calls]
    assert len(bodies) == 2 and bodies[0] == bodies[1]
    assert bodies[0]["status"] == "COMPLETED" and bodies[0]["speed_mps"] == 3.0


def test_failed_ack_retry_keeps_reason():
    sess = FakeSession(fail_first=1)
    ag = _agent(sess)
    ag._records["CMD-001"].received_acked = True
    ag._on_command_result_raw("CMD-001", "FAILED", 3.0, "boundary_reached")
    ag._flush_acks()
    time.sleep(0.02)
    ag._flush_acks()
    bodies = [b for _, b in sess.calls]
    assert bodies[0] == bodies[1] and bodies[0]["reason"] == "boundary_reached"


class LossySession:
    """Le serveur recoit l'ACK, mais la reponse est perdue la 1re fois."""
    def __init__(self, client):
        self.client, self.lost, self.codes = client, False, []

    def post(self, url, json=None, timeout=None):
        r = self.client.post(url.replace("http://testserver", ""), json=json)
        self.codes.append(r.status_code)
        if not self.lost:
            self.lost = True
            raise requests.ConnectionError("reponse perdue")
        return r


def test_lost_ack_response_then_retry_is_accepted_by_mock(client):
    cid = _delivered_command(client)
    sess = LossySession(client)
    ag = VehicleAgent(Vehicle(DEFAULT_VEHICLES["CAR-01"]), "http://testserver")
    ag._safety_cmd_session = sess
    ag._handle_command({**CMD, "command_id": cid})
    ag._flush_acks()                    # le serveur voit l'ACK, le vehicule non
    time.sleep(0.02)
    ag._flush_acks()                    # retry : doit etre identique -> 200, pas 409
    assert sess.codes == [200, 200]
    assert mock_api.state.commands[cid]["status"] == "RECEIVED"
