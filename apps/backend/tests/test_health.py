from fastapi.testclient import TestClient

from app.api import health as health_module
from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_health_reports_unreachable_ollama(monkeypatch):
    monkeypatch.setattr(health_module, "ollama_reachable", lambda _url: False)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "ollama": "unreachable"}


def test_health_reports_reachable_ollama(monkeypatch):
    monkeypatch.setattr(health_module, "ollama_reachable", lambda _url: True)
    assert client.get("/health").json()["ollama"] == "reachable"


def test_ollama_reachable_false_on_closed_port():
    assert health_module.ollama_reachable("http://127.0.0.1:9", timeout=0.2) is False


def test_unhandled_exception_returns_json_500():
    @app.get("/_boom", include_in_schema=False)
    def boom():
        raise RuntimeError("boom")

    resp = client.get("/_boom")
    assert resp.status_code == 500
    assert resp.json() == {"detail": "Internal server error"}
