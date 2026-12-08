import json
import smtplib

import pytest

from assistant.escalation import EmailEscalator, SmtpSettings
from assistant.generators import OpenAICompatibleGenerator


def fake_transport(reply: dict, calls: list):
    def transport(url, headers, payload, timeout):
        calls.append((url, headers, payload))
        return {
            "choices": [{"message": {"content": json.dumps(reply)}}],
            "usage": {"prompt_tokens": 900, "completion_tokens": 40},
        }

    return transport


def use_llm(assistant, reply):
    calls = []
    assistant.generator = OpenAICompatibleGenerator(
        "key", "some-model", "https://llm.example/v1", transport=fake_transport(reply, calls)
    )
    return calls


def test_llm_answer_with_valid_source(assistant):
    calls = use_llm(assistant, {
        "can_answer": True,
        "answer": "Recordings are kept for 90 days.",
        "sources": ["06-privacy-and-recordings#retention"],
    })
    result = assistant.ask("How long are session recordings stored?")
    assert result.decision == "answered"
    assert result.backend == "openai"
    assert result.citations[0]["chunk_id"] == "06-privacy-and-recordings#retention"
    url, headers, payload = calls[0]
    assert url == "https://llm.example/v1/chat/completions"
    assert headers["Authorization"] == "Bearer key"
    assert payload["temperature"] == 0
    assert "06-privacy-and-recordings#retention" in payload["messages"][1]["content"]


def test_llm_invented_source_is_rejected(assistant):
    use_llm(assistant, {"can_answer": True, "answer": "Ninety days.", "sources": ["made-up#id"]})
    result = assistant.ask("How long are session recordings stored?")
    assert result.decision == "escalated"
    assert result.reason == "invalid_model_output"


def test_llm_decline_hands_off(assistant):
    use_llm(assistant, {"can_answer": False})
    result = assistant.ask("How long are session recordings stored?")
    assert result.reason == "model_declined"


def test_llm_garbage_hands_off(assistant):
    assistant.generator = OpenAICompatibleGenerator(
        "key", "m", transport=lambda *a: {"choices": [{"message": {"content": "not json"}}]}
    )
    assert assistant.ask("How long are session recordings stored?").reason == "invalid_model_output"


def test_llm_requires_key_and_model():
    with pytest.raises(ValueError):
        OpenAICompatibleGenerator("", "m")
    with pytest.raises(ValueError):
        OpenAICompatibleGenerator("k", "")


class FakeSMTP:
    sent = []

    def __init__(self, host, port, timeout):
        self.host, self.port = host, port

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self):
        pass

    def login(self, user, password):
        pass

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


class FailingSMTP(FakeSMTP):
    def __init__(self, *a, **k):
        raise smtplib.SMTPConnectError(421, "unavailable")


def test_smtp_delivery_and_outbox_copy(tmp_path):
    esc = EmailEscalator("t@example.com", "f@example.com", tmp_path, SmtpSettings("smtp.example"),
                         smtp_factory=FakeSMTP)
    result = esc.escalate(record_id="r1", question="Help?", reason="low_confidence", candidates=[])
    assert result.delivery == "smtp"
    assert FakeSMTP.sent[-1]["Subject"].startswith("[Hand-off]")
    assert (tmp_path / f"{result.escalation_id}.eml").exists()


def test_smtp_failure_keeps_the_outbox_copy(tmp_path):
    esc = EmailEscalator("t@example.com", "f@example.com", tmp_path, SmtpSettings("smtp.example"),
                         smtp_factory=FailingSMTP)
    result = esc.escalate(record_id="r1", question="Help?", reason="complaint", candidates=[])
    assert result.delivery == "outbox_after_smtp_error"
    assert "SMTPConnectError" in result.error
    assert (tmp_path / f"{result.escalation_id}.eml").exists()
