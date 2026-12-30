import json

import pytest
from fastapi.testclient import TestClient

from app.audit import read_recent_events
from app.main import app
from app import rag


def test_failed_index_write_preserves_previous_ids(monkeypatch):
    class Collection:
        def __init__(self):
            self.ids = {"old"}

        def get(self, **kwargs):
            return {"ids": list(self.ids)}

        def upsert(self, ids, **kwargs):
            self.ids.add(ids[0])
            raise RuntimeError("write failed")

        def delete(self, ids):
            self.ids.difference_update(ids)

    collection = Collection()
    monkeypatch.setattr(rag, "collection_for_configured_path", lambda: collection)
    monkeypatch.setattr(rag, "_document_chunks", lambda: [
        (rag.SourceDocument("Title", "file.md", "employee", "text"), 0, "text")
    ])
    monkeypatch.setattr(rag, "embed_texts", lambda texts: [[1.0, 0.0]])
    with pytest.raises(RuntimeError, match="write failed"):
        rag.rebuild_index()
    assert collection.ids == {"old"}


def test_audit_access_and_sanitization(monkeypatch, tmp_path):
    path = tmp_path / "audit.jsonl"
    monkeypatch.setenv("RAGSHIELD_AUDIT_LOG", str(path))
    monkeypatch.setenv("RAGSHIELD_EMPLOYEE_TOKEN", "test-employee")
    monkeypatch.setenv("RAGSHIELD_HR_TOKEN", "test-hr")
    event = {"timestamp": "2026-12-31T10:00:00+00:00", "action": "document_search",
             "role": "employee", "outcome": "success", "result_count": 1}
    path.write_text("\n".join([
        json.dumps(event),
        json.dumps({**event, "timestamp": "private text"}),
        "invalid json",
        json.dumps({**event, "result_count": 2, "secret": "private text"}),
    ]) + "\n", encoding="utf-8")
    client = TestClient(app)
    assert client.get("/audit/events").status_code == 401
    assert client.get("/audit/events", headers={"Authorization": "Bearer test-employee"}).status_code == 403
    headers = {"Authorization": "Bearer test-hr"}
    assert client.get("/audit/events?limit=101", headers=headers).status_code == 422
    # Denied access itself creates audit events. Restore the fixture for ordering checks.
    path.write_text("\n".join([
        json.dumps(event),
        json.dumps({**event, "timestamp": "private text"}),
        "invalid json",
        json.dumps({**event, "result_count": 2, "secret": "private text"}),
    ]) + "\n", encoding="utf-8")
    response = client.get("/audit/events?limit=1", headers=headers)
    assert response.status_code == 200
    assert response.json()["events"] == [{**event, "result_count": 2}]
    assert len(read_recent_events(100)) == 2
    assert "private text" not in response.text


def test_distance_cutoff_filters_answer_context(monkeypatch, tmp_path):
    monkeypatch.setenv("RAGSHIELD_MAX_COSINE_DISTANCE", "0.2")
    monkeypatch.setenv("RAGSHIELD_EMPLOYEE_TOKEN", "test-employee")
    monkeypatch.setenv("RAGSHIELD_HR_TOKEN", "test-hr")
    monkeypatch.setenv("RAGSHIELD_AUDIT_LOG", str(tmp_path / "audit.jsonl"))
    monkeypatch.setattr(rag, "embed_texts", lambda texts: [[1.0, 0.0]])

    class Collection:
        def query(self, **kwargs):
            assert kwargs["where"] == {"access_level": {"$in": ["employee"]}}
            return {"documents": [["weak match"]], "metadatas": [[
                {"access_level": "employee", "source": "file.md", "title": "Title"}
            ]], "distances": [[0.8]]}

    monkeypatch.setattr(rag, "collection_for_configured_path", lambda: Collection())
    response = TestClient(app).post("/documents/answer", json={"query": "Question"},
                                    headers={"Authorization": "Bearer test-employee"})
    assert response.status_code == 200
    assert response.json()["sources"] == []
    monkeypatch.setenv("RAGSHIELD_MAX_COSINE_DISTANCE", "nan")
    assert TestClient(app).get("/documents/semantic-search?q=test",
        headers={"Authorization": "Bearer test-employee"}).status_code == 500
