from pathlib import Path

import pytest

from assistant.audit import AuditLog
from assistant.escalation import EmailEscalator
from assistant.core import DocumentAssistant
from assistant.ingest import load_documents

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "data" / "docs"


@pytest.fixture(scope="session")
def chunks():
    return load_documents(DOCS)


@pytest.fixture
def assistant(tmp_path, chunks):
    return DocumentAssistant(
        chunks,
        escalator=EmailEscalator("team@example.com", "bot@example.com", tmp_path / "outbox"),
        audit_log=AuditLog(tmp_path / "audit_log.jsonl"),
    )
