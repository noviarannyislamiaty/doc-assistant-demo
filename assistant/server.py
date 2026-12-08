"""A small web chat for demos, using only the standard library."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import DocumentAssistant

MAX_BODY = 16_000

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Document Assistant</title>
<style>
  :root { --ink:#1d2330; --muted:#5b6475; --line:#dde2ea; --accent:#2457c5; --warn:#a4570b; --bg:#f6f7f9; }
  * { box-sizing: border-box; }
  body { margin:0; font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; color:var(--ink); background:var(--bg); }
  main { max-width:760px; margin:0 auto; padding:32px 20px 120px; }
  h1 { font-size:22px; margin:0 0 4px; }
  .sub { color:var(--muted); margin:0 0 24px; font-size:14px; }
  .msg { background:#fff; border:1px solid var(--line); border-radius:10px; padding:14px 16px; margin:12px 0; }
  .q { background:#eef3fd; border-color:#d3e0fa; }
  .meta { margin-top:10px; font-size:13px; color:var(--muted); }
  .src { display:inline-block; margin:4px 6px 0 0; padding:2px 8px; border-radius:999px; background:#eef3fd; color:var(--accent); }
  .handoff { display:inline-block; padding:2px 8px; border-radius:999px; background:#fdf1e3; color:var(--warn); font-weight:600; }
  form { position:fixed; left:0; right:0; bottom:0; background:#fff; border-top:1px solid var(--line); padding:14px 20px; }
  .row { max-width:760px; margin:0 auto; display:flex; gap:10px; }
  input { flex:1; font:inherit; padding:10px 12px; border:1px solid var(--line); border-radius:8px; }
  button { font:inherit; padding:10px 18px; border:0; border-radius:8px; background:var(--accent); color:#fff; cursor:pointer; }
  button:disabled { opacity:.6; cursor:wait; }
</style>
</head>
<body>
<main>
  <h1>Document Assistant</h1>
  <p class="sub">Answers only from the loaded documents and shows the source. Anything it cannot answer goes to a person by email.</p>
  <div id="log"></div>
</main>
<form id="f"><div class="row">
  <input id="q" autocomplete="off" placeholder="Ask about the documents" maxlength="1000" required>
  <button id="b">Ask</button>
</div></form>
<script>
const log = document.getElementById('log');
function add(cls, text) {
  const d = document.createElement('div'); d.className = 'msg ' + cls;
  const p = document.createElement('div'); p.textContent = text; d.appendChild(p);
  log.appendChild(d); window.scrollTo(0, document.body.scrollHeight); return d;
}
document.getElementById('f').addEventListener('submit', async (e) => {
  e.preventDefault();
  const input = document.getElementById('q'), btn = document.getElementById('b');
  const question = input.value.trim(); if (!question) return;
  add('q', question); input.value = ''; btn.disabled = true;
  try {
    const r = await fetch('/api/ask', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({question})});
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || r.statusText);
    const box = add('a', data.answer);
    const meta = document.createElement('div'); meta.className = 'meta';
    if (data.decision === 'escalated') {
      const h = document.createElement('span'); h.className = 'handoff';
      h.textContent = 'Handed to a person: ' + (data.reason_label || data.reason); meta.appendChild(h);
    }
    for (const c of data.citations) {
      const s = document.createElement('span'); s.className = 'src'; s.textContent = c.citation; meta.appendChild(s);
    }
    box.appendChild(meta);
  } catch (err) { add('a', 'Error: ' + err.message); }
  finally { btn.disabled = false; input.focus(); }
});
</script>
</body>
</html>
"""


def make_handler(assistant: DocumentAssistant):
    class Handler(BaseHTTPRequestHandler):
        server_version = "DocumentAssistant/0.1"

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, data: dict) -> None:
            self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")

        def do_GET(self):  # noqa: N802
            if self.path in ("/", "/index.html"):
                self._send(HTTPStatus.OK, PAGE.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/health":
                self._json(HTTPStatus.OK, {"status": "ok"})
            else:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})

        def do_POST(self):  # noqa: N802
            if self.path != "/api/ask":
                self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
                return
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                self._json(HTTPStatus.BAD_REQUEST, {"error": "body must be 1 to 16000 bytes"})
                return
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
                question = payload["question"]
                if not isinstance(question, str):
                    raise TypeError
            except (ValueError, KeyError, TypeError):
                self._json(HTTPStatus.BAD_REQUEST, {"error": 'send JSON like {"question": "..."}'})
                return
            self._json(HTTPStatus.OK, assistant.ask(question[:1000]).to_dict())

        def log_message(self, fmt, *args):  # keep the console quiet; the audit log has the details
            return

    return Handler


def make_server(assistant: DocumentAssistant, host: str = "127.0.0.1", port: int = 8000):
    return ThreadingHTTPServer((host, port), make_handler(assistant))
