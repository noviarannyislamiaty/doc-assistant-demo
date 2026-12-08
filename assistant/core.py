"""The assistant: retrieve, decide, answer with sources or hand off, and log."""

from __future__ import annotations

import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .audit import AuditLog
from .config import Settings
from .escalation import EmailEscalator
from .generators import ExtractiveGenerator, Generator, OpenAICompatibleGenerator
from .ingest import Chunk, load_documents
from .intent import REASON_LABELS, classify
from .retrieval import BM25Index, build_query

HANDOFF_MESSAGE = (
    "I can't answer that reliably from our documents, so I've passed your question "
    "to a member of our team. They will reply to you by email."
)


@dataclass
class Result:
    record_id: str
    question: str
    decision: str  # "answered" or "escalated"
    answer: str
    citations: list[dict] = field(default_factory=list)
    reason: str | None = None
    escalation: dict | None = None
    confidence: dict = field(default_factory=dict)
    backend: str = ""
    latency_ms: float = 0.0

    @property
    def reason_label(self) -> str | None:
        return REASON_LABELS.get(self.reason, self.reason) if self.reason else None

    def to_dict(self) -> dict:
        data = asdict(self)
        data["reason_label"] = self.reason_label
        return data


class DocumentAssistant:
    def __init__(
        self,
        chunks: list[Chunk],
        *,
        escalator: EmailEscalator,
        audit_log: AuditLog,
        generator: Generator | None = None,
        top_k: int = 4,
        min_coverage: float = 0.6,
        min_score: float = 1.0,
        max_sentences: int = 2,
        handoff_message: str = HANDOFF_MESSAGE,
    ):
        self.index = BM25Index(chunks)
        self.by_id = {c.chunk_id: c for c in chunks}
        self.escalator = escalator
        self.audit_log = audit_log
        self.generator = generator or ExtractiveGenerator(self.index, max_sentences)
        self.top_k = top_k
        self.min_coverage = min_coverage
        self.min_score = min_score
        self.handoff_message = handoff_message

    @classmethod
    def from_settings(cls, settings: Settings, runs_dir: Path | None = None) -> "DocumentAssistant":
        runs_dir = Path(runs_dir or settings.runs_dir)
        chunks = load_documents(settings.docs_dir)
        escalator = EmailEscalator(
            settings.handoff_to, settings.handoff_from, runs_dir / "outbox", settings.smtp
        )
        audit_log = AuditLog(runs_dir / "audit_log.jsonl")
        assistant = cls(
            chunks,
            escalator=escalator,
            audit_log=audit_log,
            top_k=settings.top_k,
            min_coverage=settings.min_coverage,
            min_score=settings.min_score,
            max_sentences=settings.max_sentences,
        )
        if settings.backend == "openai":
            assistant.generator = OpenAICompatibleGenerator(
                settings.llm_api_key or "", settings.llm_model or "", settings.llm_base_url
            )
        elif settings.backend != "extractive":
            raise ValueError(f"Unknown backend: {settings.backend}")
        return assistant

    def _rerank(self, query, hits):
        """Prefer the candidate that supports the most of the question.

        BM25 rewards repeated words, so a passage that repeats one query word
        can outrank the passage that contains all of them. Among the top-k
        candidates the one with the highest coverage wins; BM25 breaks ties.
        """
        scored = [(round(self.index.coverage(query, h.position), 3), h) for h in hits]
        scored.sort(key=lambda pair: (-pair[0], -pair[1].score, pair[1].position))
        return [h for _, h in scored], [c for c, _ in scored]

    def ask(self, question: str) -> Result:
        started = time.perf_counter()
        record_id = uuid.uuid4().hex
        question = " ".join(str(question).split())
        reason: str | None = None
        hits = []
        confidence: dict = {}
        usage: dict = {}
        draft = None

        if not question:
            reason = "empty_question"
        else:
            reason = classify(question)

        if reason is None:
            query = build_query(question)
            if not query.coverage_terms:
                reason = "no_content"
            else:
                hits = self.index.search(query, self.top_k)
                if not hits:
                    reason = "no_match"
                else:
                    hits, coverages = self._rerank(query, hits)
                    top = hits[0]
                    coverage = coverages[0]
                    confidence = {"top_score": round(top.score, 3), "coverage": round(coverage, 3)}
                    if top.score < self.min_score or coverage < self.min_coverage:
                        reason = "low_confidence"
                    else:
                        try:
                            draft = self.generator.generate(question, query, hits)
                            usage = draft.usage
                            if not draft.can_answer:
                                reason = draft.reason or "model_declined"
                        except Exception as exc:  # fail safe: a person answers instead
                            reason = "generator_error"
                            confidence["error"] = f"{type(exc).__name__}: {exc}"[:300]

        if reason is None and draft is not None:
            cited = [self.by_id[i] for i in draft.chunk_ids if i in self.by_id]
            result = Result(
                record_id=record_id,
                question=question,
                decision="answered",
                answer=draft.answer,
                citations=[
                    {"chunk_id": c.chunk_id, "doc_id": c.doc_id, "section": c.section,
                     "citation": c.citation}
                    for c in cited
                ],
                confidence=confidence,
                backend=self.generator.name,
            )
        else:
            escalation = self.escalator.escalate(
                record_id=record_id,
                question=question or "(empty)",
                reason=reason or "low_confidence",
                candidates=[h.chunk for h in hits],
            )
            result = Result(
                record_id=record_id,
                question=question,
                decision="escalated",
                answer=self.handoff_message,
                reason=reason,
                escalation=escalation.to_dict(),
                confidence=confidence,
                backend=self.generator.name,
            )

        result.latency_ms = round((time.perf_counter() - started) * 1000, 2)
        record = result.to_dict()
        record["timestamp"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        record["usage"] = usage
        self.audit_log.write(record)
        return result
