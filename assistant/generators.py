"""Answer generators.

ExtractiveGenerator works offline and quotes the best sentences of the
top passage. OpenAICompatibleGenerator calls any chat-completions API
(OpenAI or a compatible server) and must cite passage ids it was given.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Callable, Protocol

from .retrieval import BM25Index, Hit, Query
from .text import expand, split_sentences, tokenize


@dataclass
class Draft:
    can_answer: bool
    answer: str = ""
    chunk_ids: list[str] = field(default_factory=list)
    reason: str = ""
    usage: dict = field(default_factory=dict)


class Generator(Protocol):
    name: str

    def generate(self, question: str, query: Query, hits: list[Hit]) -> Draft: ...


class ExtractiveGenerator:
    """Quote the sentences of the top passage that best match the question."""

    name = "extractive"

    def __init__(self, index: BM25Index, max_sentences: int = 2):
        self.index = index
        self.max_sentences = max_sentences

    def _sentence_score(self, sentence: str, query: Query) -> float:
        tokens = set(tokenize(sentence))
        return sum(self.index.idf(t) for t in query.terms if expand(t) & tokens)

    def generate(self, question: str, query: Query, hits: list[Hit]) -> Draft:
        top = hits[0].chunk
        sentences = split_sentences(top.text)
        scored = [(self._sentence_score(s, query), i, s) for i, s in enumerate(sentences)]
        best = sorted((x for x in scored if x[0] > 0), key=lambda x: (-x[0], x[1]))
        chosen = sorted(best[: self.max_sentences], key=lambda x: x[1])
        if not chosen:
            return Draft(can_answer=False, reason="no_supporting_sentence")
        answer = " ".join(s for _, _, s in chosen)
        return Draft(can_answer=True, answer=answer, chunk_ids=[top.chunk_id])


Transport = Callable[[str, dict, dict, float], dict]

SYSTEM_PROMPT = """You answer customer questions using ONLY the passages provided.
Rules:
- If the passages fully answer the question, answer in at most three sentences.
- Do not add facts, numbers or advice that are not in the passages.
- If the passages do not fully answer it, or the question asks you to take an action,
  set can_answer to false.
- Cite the id of every passage you used.
Reply with JSON only: {"can_answer": true|false, "answer": "...", "sources": ["<passage id>", ...]}"""


def _urllib_transport(url: str, headers: dict, payload: dict, timeout: float) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"API returned HTTP {exc.code}: {detail}") from exc


class OpenAICompatibleGenerator:
    """Grounded generation through a chat-completions endpoint."""

    name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://api.openai.com/v1",
        transport: Transport | None = None,
        timeout: float = 30.0,
        max_context_chars: int = 6000,
    ):
        if not api_key:
            raise ValueError("An API key is required for the openai backend (set LLM_API_KEY)")
        if not model:
            raise ValueError("A model name is required for the openai backend (set LLM_MODEL)")
        self.api_key = api_key
        self.model = model
        self.url = base_url.rstrip("/") + "/chat/completions"
        self.transport = transport or _urllib_transport
        self.timeout = timeout
        self.max_context_chars = max_context_chars

    def _context(self, hits: list[Hit]) -> str:
        blocks, used = [], 0
        for hit in hits:
            block = f"[{hit.chunk.chunk_id}] {hit.chunk.citation}\n{hit.chunk.text}"
            if used + len(block) > self.max_context_chars and blocks:
                break
            blocks.append(block)
            used += len(block)
        return "\n\n".join(blocks)

    def generate(self, question: str, query: Query, hits: list[Hit]) -> Draft:
        payload = {
            "model": self.model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Passages:\n{self._context(hits)}\n\nQuestion: {question}",
                },
            ],
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        data = self.transport(self.url, headers, payload, self.timeout)
        usage = data.get("usage", {}) or {}
        try:
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)
        except (KeyError, IndexError, TypeError, json.JSONDecodeError):
            return Draft(can_answer=False, reason="invalid_model_output", usage=usage)

        if not parsed.get("can_answer"):
            return Draft(can_answer=False, reason="model_declined", usage=usage)
        allowed = {h.chunk.chunk_id for h in hits}
        sources = [s for s in parsed.get("sources", []) if isinstance(s, str)]
        answer = str(parsed.get("answer", "")).strip()
        if not answer or not sources or not set(sources) <= allowed:
            return Draft(can_answer=False, reason="invalid_model_output", usage=usage)
        return Draft(can_answer=True, answer=answer, chunk_ids=sources, usage=usage)
