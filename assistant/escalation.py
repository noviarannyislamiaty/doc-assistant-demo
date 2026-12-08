"""Hand a question to a person by email.

Every hand-off is written to the outbox as an .eml file, which serves as an
audit copy. When SMTP settings are present the message is also sent.
"""

from __future__ import annotations

import smtplib
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path

from .ingest import Chunk
from .intent import REASON_LABELS


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int = 587
    user: str | None = None
    password: str | None = None
    starttls: bool = True


@dataclass(frozen=True)
class Escalation:
    escalation_id: str
    to: str
    subject: str
    eml_path: str
    delivery: str  # "outbox", "smtp" or "outbox_after_smtp_error"
    error: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class EmailEscalator:
    def __init__(
        self,
        to_addr: str,
        from_addr: str,
        outbox_dir: str | Path,
        smtp: SmtpSettings | None = None,
        smtp_factory=smtplib.SMTP,
    ):
        self.to_addr = to_addr
        self.from_addr = from_addr
        self.outbox_dir = Path(outbox_dir)
        self.outbox_dir.mkdir(parents=True, exist_ok=True)
        self.smtp = smtp
        self.smtp_factory = smtp_factory

    def _build(self, escalation_id, record_id, question, reason, candidates) -> EmailMessage:
        label = REASON_LABELS.get(reason, reason)
        snippet = question if len(question) <= 60 else question[:57] + "..."
        msg = EmailMessage()
        msg["From"] = self.from_addr
        msg["To"] = self.to_addr
        msg["Subject"] = f"[Hand-off] {label}: {snippet}"
        msg["Date"] = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
        msg["X-Assistant-Record-Id"] = record_id
        msg["X-Assistant-Escalation-Id"] = escalation_id
        lines = [
            "The assistant did not answer this question and passed it to you.",
            "",
            f"Question: {question}",
            f"Reason: {label} ({reason})",
            f"Log record: {record_id}",
            "",
        ]
        if candidates:
            lines.append("Closest passages found (for reference, not verified):")
            lines.extend(f"- {c.citation}" for c in candidates)
        else:
            lines.append("No related passages were found.")
        lines += ["", "Please reply to the customer directly."]
        msg.set_content("\n".join(lines))
        return msg

    def escalate(
        self, *, record_id: str, question: str, reason: str, candidates: list[Chunk]
    ) -> Escalation:
        escalation_id = uuid.uuid4().hex
        msg = self._build(escalation_id, record_id, question, reason, candidates)
        path = self.outbox_dir / f"{escalation_id}.eml"
        path.write_bytes(msg.as_bytes())

        delivery, error = "outbox", None
        if self.smtp is not None:
            try:
                with self.smtp_factory(self.smtp.host, self.smtp.port, timeout=15) as client:
                    if self.smtp.starttls:
                        client.starttls()
                    if self.smtp.user:
                        client.login(self.smtp.user, self.smtp.password or "")
                    client.send_message(msg)
                delivery = "smtp"
            except (OSError, smtplib.SMTPException) as exc:
                delivery, error = "outbox_after_smtp_error", f"{type(exc).__name__}: {exc}"
        return Escalation(escalation_id, self.to_addr, str(msg["Subject"]), str(path), delivery, error)
