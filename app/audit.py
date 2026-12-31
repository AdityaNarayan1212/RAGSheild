"""Write minimal local JSON Lines audit events without user content or secrets."""

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from app.config import Role

PROJECT_ROOT = Path(__file__).resolve().parents[1]
_write_lock = threading.Lock()
MAX_AUDIT_READ_BYTES = 256 * 1024
_AUDIT_ACTIONS = {"auth_denied", "document_answer", "document_index", "document_search"}
_AUDIT_ROLES = {"employee", "hr", "unknown"}
_AUDIT_OUTCOMES = {"denied", "empty", "success"}


def _audit_log_path() -> Path:
    configured_path = Path(os.getenv("RAGSHIELD_AUDIT_LOG", "logs/audit.jsonl"))
    return configured_path if configured_path.is_absolute() else PROJECT_ROOT / configured_path


def _valid_timestamp(value: object) -> bool:
    if not isinstance(value, str) or len(value) > 80:
        return False
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def record_event(
    action: Literal["auth_denied", "document_answer", "document_index", "document_search"],
    role: Role | Literal["unknown"],
    outcome: Literal["denied", "empty", "success"],
    result_count: int = 0,
) -> None:
    """Append a controlled event; caller-provided text and credentials are excluded."""
    log_path = _audit_log_path()
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "role": role,
        "outcome": outcome,
        "result_count": result_count,
    }

    with _write_lock:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as log_file:
            log_file.write(json.dumps(event, separators=(",", ":")) + "\n")


def read_recent_events(limit: int) -> list[dict[str, object]]:
    """Read a bounded tail and return only recognized, non-sensitive event fields."""
    if not 1 <= limit <= 100:
        raise ValueError("Audit event limit must be between 1 and 100.")

    log_path = _audit_log_path()
    with _write_lock:
        try:
            with log_path.open("rb") as log_file:
                log_file.seek(0, os.SEEK_END)
                file_size = log_file.tell()
                start = max(0, file_size - MAX_AUDIT_READ_BYTES)
                log_file.seek(start)
                content = log_file.read(MAX_AUDIT_READ_BYTES)
        except FileNotFoundError:
            return []

    if start:
        first_newline = content.find(b"\n")
        content = content[first_newline + 1 :] if first_newline >= 0 else b""

    events: list[dict[str, object]] = []
    for line in reversed(content.splitlines()):
        try:
            event = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue

        if not isinstance(event, dict):
            continue
        timestamp = event.get("timestamp")
        action = event.get("action")
        role = event.get("role")
        outcome = event.get("outcome")
        result_count = event.get("result_count")
        if (
            not _valid_timestamp(timestamp)
            or not isinstance(action, str)
            or action not in _AUDIT_ACTIONS
            or not isinstance(role, str)
            or role not in _AUDIT_ROLES
            or not isinstance(outcome, str)
            or outcome not in _AUDIT_OUTCOMES
            or not isinstance(result_count, int)
            or isinstance(result_count, bool)
            or result_count < 0
        ):
            continue

        events.append(
            {
                "timestamp": timestamp,
                "action": action,
                "role": role,
                "outcome": outcome,
                "result_count": result_count,
            }
        )
        if len(events) == limit:
            break

    return events
