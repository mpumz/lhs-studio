"""Small local LHS Studio server for running and reviewing Ollama prompts."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DATA = ROOT / "data"
DB = DATA / "runs.sqlite3"
HOST = "127.0.0.1"
PORT = int(os.environ.get("LHS_PORT", "8765"))
OLLAMA_URL = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
MAX_PROMPT_CHARS = 20000
MAX_OUTPUT_TOKENS = 2048
RUN_LOCK = threading.Lock()


def connect_db():
    DATA.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB)
    connection.row_factory = sqlite3.Row
    connection.execute("""CREATE TABLE IF NOT EXISTS runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
        model TEXT NOT NULL, prompt TEXT NOT NULL, response TEXT NOT NULL,
        output_limit INTEGER NOT NULL, eval_count INTEGER, prompt_eval_count INTEGER,
        total_duration_ns INTEGER, load_duration_ns INTEGER, eval_duration_ns INTEGER,
        status TEXT NOT NULL, error TEXT)""")
    connection.commit()
    return connection


@contextmanager
def db_connection():
    connection = connect_db()
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def ollama(path: str, payload: dict | None = None, timeout: int = 180):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL + path, data=data,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def run_dict(row):
    item = dict(row)
    return item


class Handler(BaseHTTPRequestHandler):
    server_version = "LHSStudio/0.1"

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.log_date_time_string(), fmt % args))

    def send_json(self, status, value):
        data = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length > 50000:
            raise ValueError("Request is too large")
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            try:
                result = ollama("/api/tags", timeout=4)
                self.send_json(200, {"ok": True, "ollama": True, "models": len(result.get("models", []))})
            except Exception as exc:
                self.send_json(200, {"ok": True, "ollama": False, "error": str(exc)})
            return
        if path == "/api/models":
            try:
                self.send_json(200, ollama("/api/tags", timeout=5))
            except Exception as exc:
                self.send_json(502, {"error": "Cannot reach Ollama at " + OLLAMA_URL, "detail": str(exc)})
            return
        if path == "/api/runs":
            with db_connection() as db:
                rows = db.execute("SELECT * FROM runs ORDER BY id DESC LIMIT 100").fetchall()
            self.send_json(200, {"runs": [run_dict(row) for row in rows]})
            return
        if path.startswith("/api/runs/"):
            try:
                run_id = int(path.rsplit("/", 1)[1])
            except ValueError:
                self.send_json(400, {"error": "Invalid run ID"})
                return
            with db_connection() as db:
                row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
            self.send_json(404 if row is None else 200, {"error": "Run not found"} if row is None else run_dict(row))
            return
        relative = "index.html" if path == "/" else path.lstrip("/")
        candidate = (STATIC / relative).resolve()
        if STATIC.resolve() not in candidate.parents and candidate != STATIC.resolve():
            self.send_error(403)
            return
        if not candidate.is_file():
            self.send_error(404)
            return
        content_type = "text/html; charset=utf-8" if candidate.suffix == ".html" else "text/css; charset=utf-8" if candidate.suffix == ".css" else "text/javascript; charset=utf-8"
        data = candidate.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if urlparse(self.path).path != "/api/runs":
            self.send_json(404, {"error": "Unknown endpoint"})
            return
        try:
            body = self.read_json()
            model = str(body.get("model", "")).strip()
            prompt = str(body.get("prompt", "")).strip()
            output_limit = int(body.get("output_limit", 512))
            if not model or len(model) > 160:
                raise ValueError("Choose a valid local model")
            if not prompt or len(prompt) > MAX_PROMPT_CHARS:
                raise ValueError(f"Prompt must contain 1 to {MAX_PROMPT_CHARS} characters")
            if not 16 <= output_limit <= MAX_OUTPUT_TOKENS:
                raise ValueError(f"Output limit must be between 16 and {MAX_OUTPUT_TOKENS}")
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self.send_json(400, {"error": str(exc)})
            return
        if not RUN_LOCK.acquire(blocking=False):
            self.send_json(409, {"error": "Another model run is still in progress"})
            return
        try:
            started = time.perf_counter()
            try:
                result = ollama("/api/generate", {"model": model, "prompt": prompt,
                               "stream": False, "options": {"num_predict": output_limit}}, timeout=900)
                elapsed = int((time.perf_counter() - started) * 1_000_000_000)
                with db_connection() as db:
                    cursor = db.execute("""INSERT INTO runs
                        (created_at,model,prompt,response,output_limit,eval_count,prompt_eval_count,
                         total_duration_ns,load_duration_ns,eval_duration_ns,status,error)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (datetime.now(timezone.utc).isoformat(), model, prompt, result.get("response", ""),
                         output_limit, result.get("eval_count"), result.get("prompt_eval_count"),
                         result.get("total_duration", elapsed), result.get("load_duration"),
                         result.get("eval_duration"), "completed", None))
                    row = db.execute("SELECT * FROM runs WHERE id=?", (cursor.lastrowid,)).fetchone()
                self.send_json(201, run_dict(row))
            except Exception as exc:
                self.send_json(502, {"error": "The model request failed", "detail": str(exc)})
        finally:
            RUN_LOCK.release()


if __name__ == "__main__":
    connect_db().close()
    print(f"LHS Studio listening at http://{HOST}:{PORT}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
