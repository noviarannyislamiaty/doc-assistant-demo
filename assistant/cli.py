"""Command line: ask, chat, serve, evaluate, inspect."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import ROOT, Settings
from .core import DocumentAssistant
from .evaluation import run_evaluation
from .ingest import load_documents


def _settings(args) -> Settings:
    return Settings.from_env(
        docs_dir=Path(args.docs) if getattr(args, "docs", None) else None,
        backend=getattr(args, "backend", None),
        min_coverage=getattr(args, "min_coverage", None),
    )


def _print_result(result) -> None:
    print(result.answer)
    if result.decision == "answered":
        for c in result.citations:
            print(f"  Source: {c['citation']}")
    else:
        esc = result.escalation or {}
        print(f"  Handed to a person ({result.reason_label}). Email: {esc.get('eml_path')}")


def cmd_ask(args) -> int:
    assistant = DocumentAssistant.from_settings(_settings(args))
    _print_result(assistant.ask(" ".join(args.question)))
    return 0


def cmd_chat(args) -> int:
    assistant = DocumentAssistant.from_settings(_settings(args))
    print("Ask a question (empty line to quit).")
    while True:
        try:
            question = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not question:
            return 0
        _print_result(assistant.ask(question))


def cmd_serve(args) -> int:
    from .server import make_server

    assistant = DocumentAssistant.from_settings(_settings(args))
    server = make_server(assistant, args.host, args.port)
    print(f"Open http://{args.host}:{args.port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def cmd_eval(args) -> int:
    settings = _settings(args)
    exit_code = 0
    for path in args.questions:
        report = run_evaluation(path, settings, Path(args.out))
        s = report["summary"]
        print(
            f"{s['set']}: accuracy {s['answered_correctly']}/{s['answerable']}, "
            f"hand-off {s['handed_off']}/{s['out_of_scope']}, log complete {s['log_complete']} "
            f"-> {'PASS' if s['passed'] else 'FAIL'}"
        )
        exit_code |= 0 if s["passed"] else 1
    print(f"Reports written to {args.out}")
    return exit_code


def cmd_inspect(args) -> int:
    chunks = load_documents(_settings(args).docs_dir)
    for c in chunks:
        print(f"{c.chunk_id:55} {len(c.text):5} chars  {c.citation}")
    print(f"{len(chunks)} passages")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="doc-assistant", description=__doc__)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--docs", help="folder of .md, .txt or .pdf documents")
    common.add_argument("--backend", choices=["extractive", "openai"])
    common.add_argument("--min-coverage", type=float, dest="min_coverage")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ask", parents=[common], help="answer one question")
    p.add_argument("question", nargs="+")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("chat", parents=[common], help="interactive questions in the terminal")
    p.set_defaults(func=cmd_chat)

    p = sub.add_parser("serve", parents=[common], help="web chat on a local port")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("eval", parents=[common], help="run the acceptance test")
    p.add_argument(
        "questions", nargs="*",
        default=[str(ROOT / "data" / f"questions_{n}.json") for n in ("dev", "test", "holdout")],
    )
    p.add_argument("--out", default=str(ROOT / "reports"))
    p.set_defaults(func=cmd_eval)

    p = sub.add_parser("inspect", parents=[common], help="list the passages that can be cited")
    p.set_defaults(func=cmd_inspect)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
