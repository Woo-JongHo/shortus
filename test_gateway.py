import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import Mock

import gateway
from replay import BASE, load, uid


class Gateway(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.counter = Path(folder.name) / "count"
        self.server  = gateway.server("a" * 40, counter=self.counter)
        self.data    = load(BASE / "cases/F2X.json")
        answer = next(
            item for path in (BASE / "results").glob("*.json")
            for item in load(path) if item["id"] == uid(self.data)
        )
        self.server.infer = Mock(return_value=json.dumps(answer))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, data, key="a" * 40, stream=False):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.server.server_port}/review",
            data=json.dumps(data).encode(),
            headers={
                "Authorization": "Bearer " + key,
                "Accept":        "application/x-ndjson" if stream else "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                if stream:
                    return response.status, [json.loads(line) for line in response]
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            error.close()
            return error.code, None

    def test_invalid_requests_do_not_consume_quota(self):
        self.assertEqual(self.call(self.data, "bad")[0], 403)
        self.assertEqual(self.call({"source": "", "sections": ["1"] * 13})[0], 422)
        self.assertFalse(self.counter.exists())
        self.server.infer.assert_not_called()

    def test_last_request_runs_once(self):
        self.counter.write_text("99")
        self.assertEqual(self.call(self.data)[1]["fidelity"], 49)
        self.assertEqual(self.call(self.data)[0], 429)
        self.assertEqual(self.counter.read_text(), "100")
        self.server.infer.assert_called_once()

    def test_stream(self):
        status, events = self.call(self.data, stream=True)
        self.assertEqual(status, 200)
        self.assertEqual([e["stage"] for e in events[:-1]], ["accepted", "evaluating", "validating"])
        self.assertEqual(events[-1]["result"]["fidelity"], 49)
        self.server.infer.assert_called_once()

    def test_unmatched_response(self):
        data = {"source": "다른 원문입니다", "sections": ["임의 대본"]}
        self.assertEqual(self.call(data)[0], 422)
        self.assertEqual(self.counter.read_text(), "1")
