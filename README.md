# Document Assistant Demo

An assistant that answers routine questions **only from your documents**, cites the section it used, and **hands anything uncertain or out of scope to a person by email**. Every answer and every hand-off is written to an audit log.

![Web chat showing two cited answers and two hand-offs](docs/screenshot.png)

The demo runs on 8 made-up policy documents for a fictional tutoring company ("Brightline Tutoring"). No real company, customer or personal data is used.

## Results

Each question set is scored against the same acceptance test:

- At least 90% of answerable questions are answered correctly **and** cite the right section.
- 100% of out-of-scope or uncertain questions are handed to a person, not answered.
- The log has one complete record per question, and every hand-off has its email.

| Question set | Answered correctly with source | Handed to a person | Log complete | Result |
| --- | --- | --- | --- | --- |
| Holdout (written after all tuning, run once) | 18/20 (90.0%) | 8/8 (100%) | yes | Pass |
| Test | 31/33 (93.9%) | 12/12 (100%) | yes | Pass |
| Development (used for tuning) | 13/14 (92.9%) | 6/6 (100%) | yes | Pass |

How to read these numbers honestly:

- The **holdout** set is the fair estimate. It was written after the last change to the code and run once. Both of its misses were hand-offs, not wrong answers: "ill" did not match "medical reasons", and "placement test" did not match "placement assessment".
- The **test** set was run once, failed at 29/33 (87.9%), and then informed one general change: candidates are re-ranked by how much of the question they support. Its 31/33 is therefore no longer a blind score. Its two remaining misses cite the wrong section.
- All question sets were written by the same author as the documents. A client's own unseen questions are the real test.

Full per-question reports: [`reports/`](reports/).

## How it works

1. **Rules first.** Requests to take an action ("please cancel my session"), billing disputes, complaints, requests for a person and safety concerns always go to a person.
2. **Retrieve.** Documents are split into sections. BM25 finds the 4 best sections, with a small synonym list ("lesson" = "session").
3. **Check coverage.** For each candidate the assistant measures how much of the question it supports, weighting rare words more. The best-supported section wins. If coverage is below 0.6, the question is handed off. Words that appear nowhere in the documents ("summer camp") drive coverage down.
4. **Answer.** The default offline mode quotes the best one or two sentences of that section. The optional LLM mode writes the answer, must cite passage ids it was given, and any invented id or refusal becomes a hand-off.
5. **Hand off.** An email with the question, the reason and the closest sections is saved as an `.eml` file and, if SMTP is configured, sent.
6. **Log.** One JSON line per question in `runs/audit_log.jsonl`.

The design fails safe: an unclear question, a model error or an unverifiable source sends the question to a person instead of guessing.

## Quick start

Requires Python 3.10 or newer. The core has no third-party dependencies.

```bash
python -m assistant ask "How long are session recordings stored?"
python -m assistant serve            # web chat at http://127.0.0.1:8000
python -m assistant eval             # runs all three question sets, writes reports/
python -m assistant inspect          # lists every citable section
```

Run the tests:

```bash
pip install -e ".[dev]"
pytest
```

## Use your own documents

Put `.md`, `.txt` or `.pdf` files in a folder and point the assistant at it:

```bash
pip install -e ".[pdf]"              # only needed for PDFs
python -m assistant serve --docs path/to/documents
```

Markdown sections (`##` and `###` headings) and PDF pages become the citable units. For your own acceptance test, copy `data/questions_test.json` and replace the questions. Each answerable item names the expected `source` (`file-name#Section heading`) and `keywords` the answer must contain.

## Configuration

All settings are environment variables.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DOCS_DIR` | `data/docs` | Folder of documents |
| `RUNS_DIR` | `runs` | Audit log and email outbox |
| `MIN_COVERAGE` | `0.6` | Hand off below this coverage |
| `TOP_K` | `4` | Candidate sections per question |
| `HANDOFF_TO` / `HANDOFF_FROM` | example addresses | Hand-off email addresses |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_STARTTLS` | unset | Send hand-offs by SMTP; without them emails stay in `runs/outbox/` |
| `BACKEND` | `extractive` | `extractive` (offline) or `openai` |
| `LLM_API_KEY`, `LLM_MODEL`, `LLM_BASE_URL` | unset, unset, OpenAI | Any chat-completions compatible API |

If SMTP fails, the hand-off is still saved in the outbox and the log records `outbox_after_smtp_error`.

## Running cost

- **Offline mode:** no API cost. It runs on any small server.
- **LLM mode:** each call's `prompt_tokens` and `completion_tokens` are stored in the log's `usage` field. Monthly cost is those tokens multiplied by your provider's current price and your question volume. Questions handed off by the rules or the coverage check never reach the model.

## Audit log

Each line of `runs/audit_log.jsonl` holds: `record_id`, `timestamp`, `question`, `decision` (`answered` or `escalated`), `answer`, `citations`, `reason`, `escalation` (email id, path, delivery status), `confidence` (BM25 score and coverage), `backend`, `latency_ms` and `usage`.

## Limitations

- Offline mode matches words, not meaning. Paraphrases outside the synonym list are handed off; the LLM mode or embedding search would close that gap.
- Offline answers quote up to two sentences, which can include a neighbouring rule from the same section.
- Only English documents and questions were tested.
- The web chat has no login. Put it behind authentication before exposing it.

## Project layout

```
assistant/      core.py (decisions), retrieval.py, intent.py, generators.py,
                escalation.py, audit.py, evaluation.py, server.py, cli.py
data/docs/      8 synthetic policy documents
data/           question sets: dev, test, holdout
reports/        acceptance-test results
tests/          47 automated tests
```
