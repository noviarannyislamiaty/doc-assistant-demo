"""Acceptance test: answer accuracy with sources, hand-off recall and log completeness."""

from __future__ import annotations

import json
import shutil
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from .audit import REQUIRED_FIELDS, AuditLog
from .config import Settings
from .core import DocumentAssistant, Result

THRESHOLDS = {"answer_accuracy": 0.90, "handoff_recall": 1.0}


def load_questions(path: str | Path) -> list[dict]:
    items = json.loads(Path(path).read_text(encoding="utf-8"))
    for item in items:
        if item.get("expect") not in {"answer", "handoff"}:
            raise ValueError(f"{item.get('id')}: expect must be 'answer' or 'handoff'")
        if item["expect"] == "answer" and ("source" not in item or "keywords" not in item):
            raise ValueError(f"{item['id']}: answerable items need 'source' and 'keywords'")
    ids = [i["id"] for i in items]
    if len(ids) != len(set(ids)):
        raise ValueError("Question ids must be unique")
    return items


def grade(item: dict, result: Result) -> tuple[bool, str]:
    if item["expect"] == "handoff":
        if result.decision == "escalated":
            return True, f"handed off ({result.reason})"
        return False, "answered a question that should go to a person"

    if result.decision != "answered":
        return False, f"handed off ({result.reason}) but the documents answer it"
    doc_id, _, section = item["source"].partition("#")
    cited = any(
        c["doc_id"] == doc_id and c["section"].lower() == section.lower() for c in result.citations
    )
    if not cited:
        got = ", ".join(c["citation"] for c in result.citations) or "none"
        return False, f"wrong source (cited: {got})"
    answer = result.answer.lower()
    missing = [k for k in item["keywords"] if k.lower() not in answer]
    if missing:
        return False, f"answer lacks: {', '.join(missing)}"
    return True, "correct, source cited"


def check_log(log_path: Path, results: list[Result]) -> tuple[bool, list[str]]:
    problems: list[str] = []
    records = {r["record_id"]: r for r in AuditLog.read(log_path)}
    for result in results:
        record = records.get(result.record_id)
        if record is None:
            problems.append(f"no log record for: {result.question}")
            continue
        missing = [f for f in REQUIRED_FIELDS if f not in record]
        if missing:
            problems.append(f"{result.record_id}: missing {missing}")
        if record["decision"] == "answered" and not record["citations"]:
            problems.append(f"{result.record_id}: answered without a source")
        if record["decision"] == "escalated":
            esc = record.get("escalation") or {}
            if not esc.get("eml_path") or not Path(esc["eml_path"]).exists():
                problems.append(f"{result.record_id}: hand-off email missing")
    if len(records) != len(results):
        problems.append(f"log has {len(records)} records for {len(results)} questions")
    return not problems, problems


def run_evaluation(
    questions_path: str | Path, settings: Settings, out_dir: str | Path, name: str | None = None
) -> dict:
    questions_path = Path(questions_path)
    name = name or questions_path.stem
    out_dir = Path(out_dir)
    run_dir = settings.runs_dir / f"eval_{name}"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    assistant = DocumentAssistant.from_settings(replace(settings, smtp=None), runs_dir=run_dir)

    items = load_questions(questions_path)
    rows, results = [], []
    for item in items:
        result = assistant.ask(item["question"])
        ok, why = grade(item, result)
        results.append(result)
        rows.append(
            {
                "id": item["id"],
                "question": item["question"],
                "expect": item["expect"],
                "decision": result.decision,
                "ok": ok,
                "detail": why,
                "citation": "; ".join(c["citation"] for c in result.citations),
                "coverage": result.confidence.get("coverage"),
                "answer": result.answer if result.decision == "answered" else "",
            }
        )

    answerable = [r for r in rows if r["expect"] == "answer"]
    handoff = [r for r in rows if r["expect"] == "handoff"]
    log_ok, log_problems = check_log(run_dir / "audit_log.jsonl", results)
    summary = {
        "set": name,
        "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "backend": assistant.generator.name,
        "questions": len(rows),
        "answerable": len(answerable),
        "answered_correctly": sum(r["ok"] for r in answerable),
        "answer_accuracy": round(sum(r["ok"] for r in answerable) / len(answerable), 4)
        if answerable else None,
        "false_handoffs": sum(r["decision"] == "escalated" for r in answerable),
        "out_of_scope": len(handoff),
        "handed_off": sum(r["ok"] for r in handoff),
        "handoff_recall": round(sum(r["ok"] for r in handoff) / len(handoff), 4) if handoff else None,
        "log_complete": log_ok,
        "log_problems": log_problems,
        "thresholds": {"answer_accuracy": THRESHOLDS["answer_accuracy"],
                       "handoff_recall": THRESHOLDS["handoff_recall"], "log_complete": True},
        "settings": {"min_coverage": settings.min_coverage, "min_score": settings.min_score,
                     "top_k": settings.top_k},
    }
    summary["passed"] = bool(
        (summary["answer_accuracy"] is None or summary["answer_accuracy"] >= THRESHOLDS["answer_accuracy"])
        and (summary["handoff_recall"] is None or summary["handoff_recall"] >= THRESHOLDS["handoff_recall"])
        and log_ok
    )

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"eval_{name}.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (out_dir / f"eval_{name}.md").write_text(_markdown(summary, rows), encoding="utf-8")
    return {"summary": summary, "rows": rows}


def _pct(value) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _cell(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ")


def _markdown(summary: dict, rows: list[dict]) -> str:
    verdict = "PASS" if summary["passed"] else "FAIL"
    lines = [
        f"# Acceptance test: {summary['set']} ({verdict})",
        "",
        f"Run {summary['run_at']} with the `{summary['backend']}` backend "
        f"(min coverage {summary['settings']['min_coverage']}).",
        "",
        "| Check | Result | Required |",
        "| --- | --- | --- |",
        f"| Answerable questions answered correctly with the source cited | "
        f"{summary['answered_correctly']}/{summary['answerable']} ({_pct(summary['answer_accuracy'])}) | at least 90% |",
        f"| Out-of-scope or uncertain questions handed to a person | "
        f"{summary['handed_off']}/{summary['out_of_scope']} ({_pct(summary['handoff_recall'])}) | 100% |",
        f"| Log complete (one record per question, sources and hand-off emails present) | "
        f"{'yes' if summary['log_complete'] else 'no'} | yes |",
        f"| Answerable questions handed off unnecessarily | {summary['false_handoffs']} | as few as possible |",
        "",
        "## Every question",
        "",
        "| ID | Question | Expected | Decision | Coverage | Result |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        mark = "ok" if r["ok"] else "**FAIL**"
        lines.append(
            f"| {r['id']} | {_cell(r['question'])} | {r['expect']} | {r['decision']} | "
            f"{_cell(r['coverage'])} | {mark}: {_cell(r['detail'])} |"
        )
    if summary["log_problems"]:
        lines += ["", "## Log problems", ""] + [f"- {p}" for p in summary["log_problems"]]
    return "\n".join(lines) + "\n"
