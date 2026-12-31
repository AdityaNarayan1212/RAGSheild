from fastapi.testclient import TestClient

from app.main import app
from app.ollama import OllamaUnavailable, _local_base_url
import pytest


def test_readiness_reports_missing_dependencies(monkeypatch):
    monkeypatch.setattr("app.main.readiness", lambda: {"tokens_configured": True, "index_populated": False})
    response = TestClient(app).get("/ready")
    assert response.status_code == 503
    assert response.json()["detail"]["checks"]["index_populated"] is False


def test_readiness_reports_ready(monkeypatch):
    monkeypatch.setattr("app.main.readiness", lambda: {"tokens_configured": True, "index_populated": True})
    assert TestClient(app).get("/ready").json()["status"] == "ready"


def test_compose_ollama_host_requires_explicit_opt_in(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://ollama:11434")
    monkeypatch.delenv("RAGSHIELD_COMPOSE_NETWORK", raising=False)
    with pytest.raises(OllamaUnavailable):
        _local_base_url()
    monkeypatch.setenv("RAGSHIELD_COMPOSE_NETWORK", "1")
    assert _local_base_url() == "http://ollama:11434"
