"""Single-user local review UI. No public listener or API key."""
import json
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import subscription
from review_engine import evaluate, examples

ROOT = Path(__file__).resolve().parent
lock = threading.Lock()


def html(local=False):
    template = (ROOT / "review.html").read_text(encoding="utf8")
    data     = json.dumps(examples(), ensure_ascii=False).replace("<", "\\u003c")
    return template.replace("/*DATA*/[]", data).replace("LOCAL=false", "LOCAL=" + str(local).lower())


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return

    def send(self, status, body, kind="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != self.server.host:
            return self.send(404, "{}")
        self.send(200, self.server.page, "text/html")

    def valid_review_request(self):
        return (
            self.path == "/review"
            and self.headers.get("Host") == self.server.host
            and self.headers.get("Origin") == "http://" + self.server.host
            and self.headers.get("Content-Type") == "application/json"
        )

    def do_POST(self):
        if not self.valid_review_request():
            return self.send(403, "{}")
        if not lock.acquire(False):
            return self.send(429, "{}")
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 200_000:
                raise ValueError("Invalid body size")
            result = evaluate(json.loads(self.rfile.read(size)))
            self.send(200, json.dumps(result))
        except FileNotFoundError:
            self.send(503, json.dumps({"error": "Codex CLI 설치를 확인하세요."}))
        except RuntimeError as error:
            self.send(503, json.dumps({"error": str(error)}))
        except subprocess.TimeoutExpired:
            self.send(504, json.dumps({"error": "평가가 130초를 넘겼습니다."}))
        except Exception:
            self.send(422, json.dumps({"error": "입력 또는 모델 응답 검증에 실패했습니다. 점수를 보류합니다."}))
        finally:
            lock.release()


def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.host = f"127.0.0.1:{server.server_port}"
        server.page = html(True)
        url = "http://" + server.host
        print(url, flush=True)
        if "--no-open" not in sys.argv:
            webbrowser.open(url)
        server.serve_forever()


if __name__ == "__main__":
    main()
