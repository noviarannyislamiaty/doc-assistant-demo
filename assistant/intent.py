"""Rules for questions that must go to a person even if the documents could match.

The assistant only answers policy questions. It never performs account
actions, handles complaints or deals with safety concerns: those go to staff.
"""

from __future__ import annotations

import re

_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "action_request",
        re.compile(
            r"\b(please|can you|could you|would you|i need you to|i want you to)\s+(please\s+)?"
            r"(cancel|refund|reschedule|rebook|book|change|delete|remove|move|update|charge|close)\b",
            re.I,
        ),
    ),
    (
        "billing_dispute",
        re.compile(
            r"\b(charged (twice|double|two times)|double[- ]charged|overcharged|wrong (amount|charge))\b",
            re.I,
        ),
    ),
    (
        "complaint",
        re.compile(r"\b(complain\w*|dispute|lawyer|legal action|sue|unacceptable)\b", re.I),
    ),
    (
        "human_requested",
        re.compile(
            r"\b((talk|speak|chat)\s+(to|with)\s+(a\s+|an\s+|the\s+|your\s+)?(real\s+)?"
            r"(person|human|manager|agent|someone|somebody|staff|supervisor)|human agent)\b",
            re.I,
        ),
    ),
    (
        "sensitive",
        re.compile(r"\b(inappropriate\w*|abus\w*|harass\w*|unsafe|threat\w*|bull(y|ied|ying))\b", re.I),
    ),
    ("urgent", re.compile(r"\b(urgent|emergency)\b", re.I)),
)

REASON_LABELS = {
    "empty_question": "Empty question",
    "action_request": "Account action requested",
    "billing_dispute": "Billing dispute",
    "complaint": "Complaint",
    "human_requested": "Person requested",
    "sensitive": "Sensitive or safeguarding matter",
    "urgent": "Marked urgent",
    "no_content": "Question has no searchable words",
    "no_match": "No matching document",
    "low_confidence": "Not clearly covered by the documents",
    "no_supporting_sentence": "No supporting sentence found",
    "model_declined": "Model judged it unanswerable",
    "invalid_model_output": "Model output failed checks",
    "generator_error": "Answer generator error",
}


def classify(question: str) -> str | None:
    """Return a hand-off reason, or None if the question may be answered."""
    for reason, pattern in _RULES:
        if pattern.search(question):
            return reason
    return None
