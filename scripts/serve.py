"""Локальний сервер: віддає web/ і зберігає історію аналізу у файл data/history/runs.json.

Запуск (з кореня репозиторію):
    python3 scripts/serve.py            # http://localhost:8080
    python3 scripts/serve.py 9000       # інший порт

Слухає лише 127.0.0.1. Папка data/ не потрапляє в git.
"""
import json
import os
import shutil
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
WEB = os.path.join(ROOT, "web")
HIST_DIR = os.path.join(ROOT, "data", "history")
HIST_FILE = os.path.join(HIST_DIR, "runs.json")
MAX_BODY = 5 * 1024 * 1024
ALLOWED_HOSTS = ("localhost", "127.0.0.1", "[::1]")


def read_history():
    if not os.path.exists(HIST_FILE):
        return {"format": "pocket-history", "version": 1, "runs": []}
    with open(HIST_FILE, encoding="utf-8") as f:
        return json.load(f)


def write_history(data):
    os.makedirs(HIST_DIR, exist_ok=True)
    if os.path.exists(HIST_FILE):
        shutil.copyfile(HIST_FILE, HIST_FILE + ".bak")   # попередня версія на випадок помилки
    tmp = HIST_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, HIST_FILE)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB, **kwargs)

    def _origin_ok(self):
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        host = origin.split("://", 1)[-1].split("/", 1)[0].split(":")[0]
        return host in ALLOWED_HOSTS

    def _json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/history":
            try:
                return self._json(200, read_history())
            except (OSError, ValueError) as e:
                return self._json(500, {"error": f"Не вдалося прочитати історію: {e}"})
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/history":
            return self._json(404, {"error": "not found"})
        if not self._origin_ok():
            return self._json(403, {"error": "origin not allowed"})
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_BODY:
            return self._json(413, {"error": "invalid body size"})
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except ValueError:
            return self._json(400, {"error": "invalid JSON"})
        if not isinstance(data, dict) or not isinstance(data.get("runs"), list):
            return self._json(400, {"error": "expected object with runs[]"})
        try:
            write_history(data)
        except OSError as e:
            return self._json(500, {"error": f"Не вдалося записати: {e}"})
        return self._json(200, {"ok": True, "runs": len(data["runs"])})

    def log_message(self, fmt, *args):
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write("[history] " + fmt % args + "\n")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Застосунок: http://localhost:{port}  ·  історія: {HIST_FILE}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
