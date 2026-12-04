"""
Runs the voice assistant with the Python brain.

    python server.py
    then open http://localhost:8000 in Chrome or Edge

The browser page (web/) handles the microphone, the voice and the display.
This server handles understanding the request and choosing the reply
(assistant/), optionally with the free local LLM if Ollama is running.

Endpoints:
    GET  /               the web page (files in web/)
    GET  /api/status     which brains are available
    POST /api/respond    {"text", "mode", "pending", "misses"} -> {"intent", "reply"}

Uses only Python's standard library. Listens on this computer only (127.0.0.1),
so nothing the caller says leaves the machine.
"""

import json
import os
import socket
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant import llm_intent
from assistant.intent import detect_intent
from assistant.responses import build_response

WEB_DIR = Path(__file__).resolve().parent / "web"
PORT = int(os.environ.get("PORT", "8000"))

# How the request is understood
MODES = {
    "rules": lambda text: {**detect_intent(text), "source": "rules"},
    "rules_first": llm_intent.rules_first,  # rules when confident, local LLM otherwise
    "hybrid": llm_intent.hybrid,            # emergency rules, then local LLM for everything else
}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # always serve the latest files while developing
        super().end_headers()

    def do_GET(self):
        if self.path == "/api/status":
            return self._send_json(200, {
                "brain": "python",
                "modes": list(MODES),
                "llm_available": llm_intent.is_available(),
                "llm_model": llm_intent.MODEL,
            })
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/respond":
            return self._send_json(404, {"error": "not found"})
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            text = str(data["text"])
        except (ValueError, KeyError, TypeError):
            return self._send_json(400, {"error": 'expected JSON like {"text": "..."}'})

        classify = MODES.get(data.get("mode"), MODES["rules"])
        intent = classify(text)
        reply = build_response(intent, text, context={"pending": data.get("pending"), "misses": data.get("misses", 0)})
        return self._send_json(200, {"intent": intent, "reply": reply})

    def log_message(self, fmt, *args):
        if self.path.startswith("/api/respond"):
            super().log_message(fmt, *args)


def port_in_use(port):
    """On Windows a second server can start on a busy port without an error, and the
    browser then reaches the other one, so check first."""
    for host in ("127.0.0.1", "::1"):
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return True
        except OSError:
            pass
    return False


if __name__ == "__main__":
    if port_in_use(PORT):
        sys.exit(f"Port {PORT} is already used by another program (maybe an old 'python -m http.server').\n"
                 f"Stop that program first, or use another port, e.g. in PowerShell:  $env:PORT=8001; python server.py")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    llm = "available" if llm_intent.is_available() else "not running (rules only)"
    print(f"Voice Health Assistant: http://localhost:{PORT}  (local LLM {llm_intent.MODEL}: {llm})")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
