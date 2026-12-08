"""BM25 retrieval over chunks, plus the coverage score used to decide on hand-off."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from .ingest import Chunk
from .text import expand, is_number, tokenize

SYNONYM_WEIGHT = 0.8


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float
    position: int


@dataclass(frozen=True)
class Query:
    """A question reduced to stemmed content terms."""

    terms: tuple[str, ...]  # original terms, in order, without duplicates
    weights: dict[str, float]  # terms plus synonyms, for BM25

    @property
    def coverage_terms(self) -> tuple[str, ...]:
        """Terms that must be supported by the passage (numbers are excluded)."""
        return tuple(t for t in self.terms if not is_number(t))


def build_query(question: str) -> Query:
    terms = tuple(dict.fromkeys(tokenize(question)))
    weights: dict[str, float] = {t: 1.0 for t in terms}
    for term in terms:
        for synonym in expand(term) - {term}:
            weights.setdefault(synonym, SYNONYM_WEIGHT)
    return Query(terms=terms, weights=weights)


def index_text(chunk: Chunk) -> str:
    """Text scored by BM25. The heading is repeated so it weighs a little more.

    The document title is left out: it is shared by every section of a
    document and would blur the ranking between sibling sections.
    """
    return f"{chunk.section}\n{chunk.section}\n{chunk.text}"


def context_text(chunk: Chunk) -> str:
    """Text used for the coverage check, where the title does count as context."""
    return f"{chunk.doc_title}\n{chunk.section}\n{chunk.text}"


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        if not chunks:
            raise ValueError("Cannot index an empty document set")
        self.chunks = list(chunks)
        self.k1 = k1
        self.b = b
        tokens = [tokenize(index_text(c)) for c in self.chunks]
        self.term_freqs = [Counter(t) for t in tokens]
        self.token_sets = [frozenset(tokenize(context_text(c))) for c in self.chunks]
        self.lengths = [len(t) for t in tokens]
        self.avg_length = sum(self.lengths) / len(self.lengths)
        self.doc_freq: Counter[str] = Counter()
        for tf in self.term_freqs:
            self.doc_freq.update(tf.keys())
        self.size = len(self.chunks)

    def idf(self, term: str) -> float:
        df = self.doc_freq.get(term, 0)
        return math.log((self.size - df + 0.5) / (df + 0.5) + 1.0)

    def score(self, position: int, weights: dict[str, float]) -> float:
        tf = self.term_freqs[position]
        norm = self.k1 * (1 - self.b + self.b * self.lengths[position] / self.avg_length)
        total = 0.0
        for term, weight in weights.items():
            freq = tf.get(term, 0)
            if freq:
                total += weight * self.idf(term) * freq * (self.k1 + 1) / (freq + norm)
        return total

    def search(self, query: Query, top_k: int = 4) -> list[Hit]:
        scored = [
            Hit(self.chunks[i], self.score(i, query.weights), i) for i in range(self.size)
        ]
        scored = [h for h in scored if h.score > 0]
        scored.sort(key=lambda h: (-h.score, h.position))
        return scored[:top_k]

    def coverage(self, query: Query, position: int) -> float:
        """Share of the question's IDF weight that the passage contains.

        A term counts as covered if it, or one of its synonyms, occurs in the
        passage. Terms that never appear in the documents carry the highest
        IDF, so a question about an unknown topic scores low even when it
        shares common words with a passage.
        """
        terms = query.coverage_terms
        if not terms:
            return 0.0
        tokens = self.token_sets[position]
        total = sum(self.idf(t) for t in terms)
        covered = sum(self.idf(t) for t in terms if expand(t) & tokens)
        return covered / total if total else 0.0
