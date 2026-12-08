"""Append-only JSON Lines log of every answer and hand-off."""

from __future__ import annotations

import json
import threading
from pathlib import Path

REQUIRED_FIELDS = (
    "record_id",
    "timestamp",
    "question",
    "decision",
    "answer",
    "citations",
    "reason",
    "escalation",
    "confidence",
    "backend",
    "latency_ms",
)


class AuditLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def write(self, record: dict) -> None:
        missing = [f for f in REQUIRED_FIELDS if f not in record]
        if missing:
            raise ValueError(f"Audit record is missing fields: {missing}")
        line = json.dumps(record, ensure_ascii=False)
        with self._lock, self.path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
            handle.flush()

    @staticmethod
    def read(path: str | Path) -> list[dict]:
        path = Path(path)
        if not path.exists():
            return []
        with path.open(encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]
