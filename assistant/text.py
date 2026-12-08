"""Text normalisation shared by indexing, retrieval and answer selection.

Everything here is deterministic and dependency-free so that the same
tokens are produced for documents and for questions.
"""

from __future__ import annotations

import re
from functools import lru_cache

_WORD_RE = re.compile(r"[a-z0-9]+")
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")

# Common English function words plus words that appear in questions but
# carry no topic ("happen", "allowed", "much" ...).
STOPWORDS = frozenset(
    """
    a an the and or but if of to in on at by for with from as is are was were be been being
    do does did done doing have has had i me my we our us you your he she him her it its they
    them their this that these those what which who whom whose when where why how can could
    would should will shall may might must there here about into over under than then so not
    no yes any all some each per also just only very please tell know want need needs get gets
    got one other another happen happens happened allowed allow allows long much many often
    take takes taken took use used using possible able okay ok still go goes make way anything
    someone something kind type sort exactly actually really like up down out don doesn didn
    isn aren wasn won can't t s ll re ve m d during which while after before again ever even
    am let lets hi hello thanks thank old work works times
    """.split()
)

# Hand-picked domain synonyms. Each group is made symmetric when loaded.
_RAW_SYNONYMS: dict[str, tuple[str, ...]] = {
    "cost": ("price", "fee", "charge"),
    "price": ("fee", "cost"),
    "cheaper": ("price", "cost", "discount"),
    "pay": ("payment", "charge", "paid"),
    "money": ("refund",),
    "reimburse": ("refund",),
    "kid": ("student", "child"),
    "child": ("student", "sibling"),
    "children": ("student", "child"),
    "son": ("student", "child"),
    "daughter": ("student", "child"),
    "teacher": ("tutor",),
    "lesson": ("session",),
    "class": ("session",),
    "hour": ("minute",),
    "move": ("reschedule", "transfer"),
    "switch": ("change", "different"),
    "laptop": ("computer", "device"),
    "phone": ("mobile",),
    "card": ("credit", "debit"),
    "record": ("recording",),
    "camera": ("webcam",),
    "store": ("keep", "kept", "retain"),
    "delete": ("deletion", "remove"),
    "speed": ("mbps", "connection"),
    "crash": ("problem", "interrupt"),
    "arrive": ("appear",),
    "add": ("combine",),
    "message": ("contact",),
    "maths": ("mathematics",),
    "math": ("mathematics",),
    "subject": ("mathematics", "english"),
    "offer": ("available",),
    "meet": ("meeting",),
    "exam": ("assessment",),
}


@lru_cache(maxsize=50_000)
def stem(word: str) -> str:
    """Light suffix stripping, applied identically to questions and documents."""
    w = word
    if w.isdigit() or len(w) <= 3:
        return w
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("sses"):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith(("ss", "us", "is")) and len(w) > 3:
        w = w[:-1]

    if w.endswith("ation") and len(w) > 7:
        w = w[:-5]
    elif w.endswith("ing") and len(w) > 5:
        w = w[:-3]
    elif w.endswith("ed") and len(w) > 4:
        w = w[:-2]
    elif w.endswith("ly") and len(w) > 5:
        w = w[:-2]

    if w.endswith("e") and not w.endswith("ee") and len(w) >= 4:
        w = w[:-1]
    if len(w) >= 3 and w[-1] == w[-2] and w[-1] not in "aeiou":
        w = w[:-1]
    return w


def tokenize(text: str, *, keep_stopwords: bool = False) -> list[str]:
    """Lower-case, split on non-alphanumerics, drop stopwords, stem."""
    words = _WORD_RE.findall(text.lower())
    if not keep_stopwords:
        words = [w for w in words if w not in STOPWORDS]
    return [stem(w) for w in words]


def split_sentences(text: str) -> list[str]:
    parts = _SENTENCE_RE.split(" ".join(text.split()))
    return [p.strip() for p in parts if p.strip()]


def is_number(token: str) -> bool:
    return token.isdigit()


def _build_synonyms() -> dict[str, frozenset[str]]:
    groups: dict[str, set[str]] = {}
    for key, values in _RAW_SYNONYMS.items():
        k = stem(key)
        stems = {stem(v) for v in values}
        groups.setdefault(k, set()).update(stems)
        for s in stems:
            groups.setdefault(s, set()).add(k)
    return {k: frozenset(v - {k}) for k, v in groups.items()}


SYNONYMS = _build_synonyms()


def expand(term: str) -> frozenset[str]:
    """The term itself plus its synonyms (all stemmed)."""
    return frozenset({term}) | SYNONYMS.get(term, frozenset())
