"""Tiny dashboard server (stdlib only): latest report + one-click re-check.

    packer serve --port 8321     # then open http://localhost:8321
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def make_server(state_dir: Path, report_provider, port: int = 8321):
    state_dir = Path(state_dir)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet
            pass

        def _send(self, code, body, ctype="text/html; charset=utf-8"):
            data = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                html_file = state_dir / "report.html"
                if html_file.exists():
                    return self._send(200, html_file.read_text(encoding="utf-8"))
                return self._send(200, _landing())
            if self.path == "/api/report":
                rep = report_provider()
                if rep is None:
                    return self._send(404, '{"error":"no report yet"}', "application/json")
                return self._send(200, json.dumps(rep, indent=2), "application/json")
            if self.path == "/api/recheck":
                rep = report_provider(run=True)
                return self._send(200, json.dumps({"ok": True, "verdict":
                                  (rep or {}).get("verdict")}), "application/json")
            return self._send(404, "not found", "text/plain")

    return ThreadingHTTPServer(("0.0.0.0", port), Handler)


def _landing() -> str:
    return """<!DOCTYPE html><html><head><meta charset="utf-8">
<title>Sprite Packer</title><style>body{font-family:system-ui;background:#0d1117;
color:#e6edf3;margin:40px}a{color:#58a6ff}</style></head><body>
<h1>🎞️ 3D-to-2D Diff &amp; Regressions Packer</h1>
<p>No report yet. Run a check first:</p>
<pre>python -m packer demo
python -m packer check --candidate NEW.png --baseline OLD.png --html .packer/report.html</pre>
<p>Then reload this page. API: <a href="/api/report">/api/report</a> ·
<a href="/api/recheck">/api/recheck</a></p></body></html>"""


def serve(state_dir, report_provider, port: int = 8321) -> None:
    httpd = make_server(state_dir, report_provider, port)
    print(f"[serve] dashboard on http://0.0.0.0:{port}  (state: {state_dir})")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[serve] stopped")
