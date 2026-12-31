"""Report local dependency readiness using boolean checks."""

import os

import httpx

from app.ollama import (
    DEFAULT_CHAT_MODEL,
    DEFAULT_EMBEDDING_MODEL,
    OllamaUnavailable,
    _local_base_url,
)
from app.vector_store import collection_for_configured_path


def _model_name(name: str) -> str:
    return name if ":" in name else f"{name}:latest"


def readiness() -> dict[str, bool]:
    employee = os.getenv("RAGSHIELD_EMPLOYEE_TOKEN", "")
    hr = os.getenv("RAGSHIELD_HR_TOKEN", "")
    checks = {"tokens_configured": bool(employee and hr and employee != hr),
              "embedding_model": False, "chat_model": False, "index_populated": False}
    try:
        with httpx.Client(timeout=3.0, trust_env=False) as client:
            response = client.get(f"{_local_base_url()}/api/tags")
            response.raise_for_status()
            models = {item["name"] for item in response.json()["models"]}
        checks["embedding_model"] = _model_name(os.getenv("EMBEDDING_MODEL", DEFAULT_EMBEDDING_MODEL)) in models
        checks["chat_model"] = _model_name(os.getenv("OLLAMA_MODEL", DEFAULT_CHAT_MODEL)) in models
    except (OllamaUnavailable, httpx.HTTPError, ValueError, KeyError, TypeError):
        pass
    try:
        checks["index_populated"] = collection_for_configured_path().count() > 0
    except Exception:
        pass
    return checks
