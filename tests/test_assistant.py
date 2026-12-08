from email import message_from_bytes
from pathlib import Path

import pytest

from assistant.audit import REQUIRED_FIELDS, AuditLog
from assistant.intent import classify
from assistant.retrieval import BM25Index, build_query


def test_retrieval_ranks_the_right_section(chunks):
    index = BM25Index(chunks)
    hits = index.search(build_query("When do prepaid packages expire?"), 3)
    assert hits[0].chunk.chunk_id == "02-pricing-and-packages#prepaid-packages"


def test_coverage_is_low_for_unknown_topics(chunks):
    index = BM25Index(chunks)
    query = build_query("Do you offer summer camps?")
    hit = index.search(query, 1)[0]
    assert index.coverage(query, hit.position) < 0.5


def test_answers_with_source(assistant):
    result = assistant.ask("How long are session recordings stored?")
    assert result.decision == "answered"
    assert "90 days" in result.answer
    assert result.citations[0]["citation"] == "Privacy and Session Recordings > Retention"


@pytest.mark.parametrize(
    "question, reason",
    [
        ("Do you offer summer camps?", "low_confidence"),
        ("Please cancel my session tomorrow.", "action_request"),
        ("I was charged twice this month", "billing_dispute"),
        ("I want to make a complaint", "complaint"),
        ("Can I speak to a real person?", "human_requested"),
        ("My tutor was inappropriate", "sensitive"),
        ("", "empty_question"),
        ("the and of?", "no_content"),
    ],
)
def test_hands_off_with_reason(assistant, question, reason):
    result = assistant.ask(question)
    assert result.decision == "escalated"
    assert result.reason == reason
    assert result.citations == []
    eml = Path(result.escalation["eml_path"])
    msg = message_from_bytes(eml.read_bytes())
    assert msg["To"] == "team@example.com"
    assert msg["X-Assistant-Record-Id"] == result.record_id


def test_policy_question_about_cancelling_is_not_an_action():
    assert classify("Can you tell me how to cancel a session?") is None
    assert classify("Can you cancel my session?") == "action_request"


def test_every_question_is_logged(assistant, tmp_path):
    a = assistant.ask("Is the placement assessment free?")
    b = assistant.ask("Do you have an iPhone app?")
    records = AuditLog.read(tmp_path / "audit_log.jsonl")
    assert [r["record_id"] for r in records] == [a.record_id, b.record_id]
    for record in records:
        assert all(field in record for field in REQUIRED_FIELDS)
    assert records[0]["decision"] == "answered" and records[0]["citations"]
    assert records[1]["decision"] == "escalated" and records[1]["escalation"]["eml_path"]


def test_generator_failure_hands_off(assistant):
    class Broken:
        name = "broken"

        def generate(self, *args):
            raise TimeoutError("API timed out")

    assistant.generator = Broken()
    result = assistant.ask("Is the placement assessment free?")
    assert result.decision == "escalated"
    assert result.reason == "generator_error"
    assert "timed out" in result.confidence["error"]


def test_audit_log_rejects_incomplete_records(tmp_path):
    with pytest.raises(ValueError):
        AuditLog(tmp_path / "log.jsonl").write({"question": "x"})
