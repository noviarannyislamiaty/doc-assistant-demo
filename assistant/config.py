"""Settings, read from environment variables with safe defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass, replace
from pathlib import Path

from .escalation import SmtpSettings

ROOT = Path(__file__).resolve().parent.parent


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    docs_dir: Path = ROOT / "data" / "docs"
    runs_dir: Path = ROOT / "runs"
    handoff_to: str = "support-team@example.com"
    handoff_from: str = "assistant@example.com"
    top_k: int = 4
    min_coverage: float = 0.6
    min_score: float = 1.0
    max_sentences: int = 2
    backend: str = "extractive"  # "extractive" or "openai"
    llm_api_key: str | None = None
    llm_model: str | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    smtp: SmtpSettings | None = None

    @classmethod
    def from_env(cls, **overrides) -> "Settings":
        env = os.environ
        smtp = None
        if env.get("SMTP_HOST"):
            smtp = SmtpSettings(
                host=env["SMTP_HOST"],
                port=int(env.get("SMTP_PORT", "587")),
                user=env.get("SMTP_USER"),
                password=env.get("SMTP_PASSWORD"),
                starttls=_env_bool("SMTP_STARTTLS", True),
            )
        settings = cls(
            docs_dir=Path(env.get("DOCS_DIR", cls.docs_dir)),
            runs_dir=Path(env.get("RUNS_DIR", cls.runs_dir)),
            handoff_to=env.get("HANDOFF_TO", cls.handoff_to),
            handoff_from=env.get("HANDOFF_FROM", cls.handoff_from),
            top_k=int(env.get("TOP_K", cls.top_k)),
            min_coverage=float(env.get("MIN_COVERAGE", cls.min_coverage)),
            min_score=float(env.get("MIN_SCORE", cls.min_score)),
            max_sentences=int(env.get("MAX_SENTENCES", cls.max_sentences)),
            backend=env.get("BACKEND", cls.backend),
            llm_api_key=env.get("LLM_API_KEY"),
            llm_model=env.get("LLM_MODEL"),
            llm_base_url=env.get("LLM_BASE_URL", cls.llm_base_url),
            smtp=smtp,
        )
        overrides = {k: v for k, v in overrides.items() if v is not None}
        return replace(settings, **overrides)
