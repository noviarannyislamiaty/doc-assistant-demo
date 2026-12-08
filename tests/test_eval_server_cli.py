import json
import threading
import urllib.error
import urllib.request
from dataclasses import replace

import pytest

from assistant.cli import main
from assistant.config import ROOT, Settings
from assistant.evaluation import load_questions, run_evaluation
from assistant.server import make_server


@pytest.mark.parametrize("name", ["questions_dev", "questions_test", "questions_holdout"])
def test_acceptance_sets_pass(tmp_path, name):
    settings = replace(Settings(), runs_dir=tmp_path / "runs")
    report = run_evaluation(ROOT / "data" / f"{name}.json", settings, tmp_path / "reports")
    summary = report["summary"]
    assert summary["answer_accuracy"] >= 0.90
    assert summary["handoff_recall"] == 1.0
    assert summary["log_complete"], summary["log_problems"]
    assert (tmp_path / "reports" / f"eval_{name}.md").exists()


def test_question_files_are_valid():
    for name in ("questions_dev", "questions_test", "questions_holdout"):
        assert load_questions(ROOT / "data" / f"{name}.json")


def test_question_sets_do_not_overlap():
    seen = set()
    for name in ("questions_dev", "questions_test", "questions_holdout"):
        questions = {q["question"] for q in load_questions(ROOT / "data" / f"{name}.json")}
        assert not seen & questions
        seen |= questions


def test_web_server(assistant):
    server = make_server(assistant, "127.0.0.1", 0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base = f"http://127.0.0.1:{port}"
        assert b"Document Assistant" in urllib.request.urlopen(base + "/").read()
        request = urllib.request.Request(
            base + "/api/ask",
            data=json.dumps({"question": "Do you accept cryptocurrency?"}).encode(),
            headers={"Content-Type": "application/json"},
        )
        data = json.loads(urllib.request.urlopen(request).read())
        assert data["decision"] == "answered"
        assert data["citations"][0]["section"] == "Accepted payment methods"
        bad = urllib.request.Request(base + "/api/ask", data=b"{}", headers={"Content-Type": "application/json"})
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(bad)
        assert err.value.code == 400
    finally:
        server.shutdown()
        server.server_close()


def test_cli_ask(capsys, tmp_path, monkeypatch):
    monkeypatch.setenv("RUNS_DIR", str(tmp_path))
    assert main(["ask", "Is", "a", "webcam", "required?"]) == 0
    out = capsys.readouterr().out
    assert "Source: Technical Requirements > Audio and video" in out
    assert (tmp_path / "audit_log.jsonl").exists()


def test_cli_reports_bad_docs_folder(capsys, tmp_path):
    assert main(["ask", "--docs", str(tmp_path / "nope"), "hello"]) == 2
    assert "Document folder not found" in capsys.readouterr().err
