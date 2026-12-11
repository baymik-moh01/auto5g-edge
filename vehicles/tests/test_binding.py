"""Le binding sur IP source doit etre reel, et ne jamais retomber sur une autre IP."""
import http.server
import threading

import pytest
import requests

from agent import VehicleAgent, make_session
from simulator import DEFAULT_VEHICLES, Vehicle


@pytest.fixture()
def peer_server():
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.client_address[0])
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", seen
    srv.shutdown()


def test_source_ip_is_really_used(peer_server):
    url, seen = peer_server
    assert make_session("127.0.0.2").get(url + "/health", timeout=2).status_code == 200
    assert make_session("127.0.0.3").get(url + "/health", timeout=2).status_code == 200
    assert seen == ["127.0.0.2", "127.0.0.3"]


def test_unknown_source_ip_fails_without_fallback(peer_server):
    url, seen = peer_server
    with pytest.raises(requests.RequestException):
        make_session("10.99.99.99").get(url + "/health", timeout=2)
    assert seen == []                    # le serveur n'a rien recu : pas de repli


def test_agent_counts_error_when_safety_ip_missing(peer_server):
    url, seen = peer_server
    ag = VehicleAgent(Vehicle(DEFAULT_VEHICLES["CAR-01"]), url, safety_ip="10.99.99.99")
    ag._send_position("safety")
    assert ag.stats["safety_err"] == 1 and ag.stats["safety_ok"] == 0 and seen == []


def test_session_ignores_proxy_environment(peer_server, monkeypatch):
    """B09 : un proxy defini dans l'environnement ne doit pas contourner le binding."""
    url, seen = peer_server
    for var in ("HTTP_PROXY", "http_proxy", "HTTPS_PROXY", "https_proxy"):
        monkeypatch.setenv(var, "http://127.0.0.1:9")        # proxy mort
    for var in ("NO_PROXY", "no_proxy"):
        monkeypatch.delenv(var, raising=False)
    # temoin : une session requests ordinaire subit le proxy et echoue
    with pytest.raises(requests.RequestException):
        requests.Session().get(url + "/health", timeout=2)
    # notre session l'ignore, avec ou sans IP source
    for ip in (None, "127.0.0.2"):
        s = make_session(ip)
        assert s.trust_env is False
        assert s.get(url + "/health", timeout=2).status_code == 200
