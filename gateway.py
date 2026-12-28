"""Authenticated Mac review endpoint for the password-protected web app."""
import json
import os
import secrets
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import review_engine
import subscription

busy  = threading.Lock()
LIMIT = 100


def reserve(counter):
    # The gateway holds busy through reservation and inference.
    used = int(counter.read_text()) if counter.exists() else 0
    if not 0 <= used < LIMIT:
        return False
    temp = counter.with_suffix('.tmp')
    temp.write_text(str(used + 1))
    temp.replace(counter)
    return True


class Gate(BaseHTTPRequestHandler):
    streaming = False

    def log_message(self, *args):
        return

    def authorized(self):
        token    = self.headers.get("Authorization", "").encode()
        expected = ("Bearer " + self.server.key).encode()
        return self.path == "/review" and secrets.compare_digest(token, expected)

    def read_document(self):
        self.connection.settimeout(10)
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 32_000:
            raise ValueError("Invalid body size")

        data     = json.loads(self.rfile.read(size))
        document = review_engine.checked_document(data)
        sections = document["sections"]
        if len(data["source"]) > 5000 or len(sections) > 12 or sum(map(len, sections)) > 1500:
            raise ValueError("Input exceeds web limits")
        return data

    def start_stream(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Cache-Control", "no-store, no-transform")
        self.send_header("Connection", "close")
        self.end_headers()
        self.streaming = True
        self.progress("accepted")

    def progress(self, stage):
        if self.streaming:
            self.write_event({'stage': stage})

    def write_event(self, event):
        data = json.dumps(event, ensure_ascii=False) + '\n'
        self.wfile.write(data.encode())
        self.wfile.flush()

    def evaluate(self, request):
        self.progress('evaluating')
        response = self.server.infer(request)
        self.progress('validating')
        return response

    def send(self, status, result):
        if self.streaming:
            return self.write_event({'result': result} if status == 200 else result)
        body = json.dumps(result, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/health':
            return self.send(200,{'ready':True})
        return self.send(404,{})

    def do_POST(self):
        if not self.authorized():
            return self.send(403, {})
        if not busy.acquire(False):
            return self.send(429, {"error": "다른 평가가 진행 중입니다."})
        try:
            data = self.read_document()
            if not reserve(self.server.counter):
                return self.send(429, {"error": "누적 체험 한도 100건에 도달했습니다."})
            if self.headers.get("Accept") == "application/x-ndjson":
                self.start_stream()
            result = review_engine.evaluate(data, self.evaluate)
            self.send(200, result)
        except (OSError, RuntimeError, subprocess.TimeoutExpired):
            self.send(503, {"error": "Mac의 Codex 연결을 확인하세요."})
        except Exception:
            self.send(422, {"error": "입력 또는 AI 응답이 검증 기준을 충족하지 못했습니다."})
        finally:
            busy.release()


def server(key, port=0, *, counter):
    if len(key) < 32:
        raise ValueError("key")
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Gate)
    httpd.counter = counter
    httpd.key     = key
    httpd.infer   = subscription.evaluate
    return httpd


if __name__ == "__main__":
    port = int(os.environ.get("SHORTUS_PORT", "18763"))
    server(os.environ["BRIDGE_KEY"], port, counter=Path(__file__).with_name(".requests")).serve_forever()
