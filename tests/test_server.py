import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen, Request

from studio import server


class StudioServerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.temp.name)
        self.db_path = self.data_dir / "runs.sqlite3"
        self.patcher_data = patch.object(server, "DATA", self.data_dir)
        self.patcher_db = patch.object(server, "DB", self.db_path)
        self.patcher_data.start(); self.patcher_db.start()
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        self.thread = threading.Thread(target=self.http.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.http.server_port}"

    def tearDown(self):
        self.http.shutdown(); self.http.server_close(); self.thread.join(timeout=2)
        self.patcher_data.stop(); self.patcher_db.stop(); self.temp.cleanup()

    def get_json(self, path):
        with urlopen(self.base + path) as response:
            return json.loads(response.read())

    def test_static_page_is_served(self):
        with urlopen(self.base + "/") as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b"LHS Studio", response.read())

    def test_model_list_uses_ollama(self):
        with patch.object(server, "ollama", return_value={"models": [{"name": "tiny"}]}):
            self.assertEqual(self.get_json("/api/models")["models"][0]["name"], "tiny")

    def test_run_is_saved_and_listed(self):
        result = {"response": "42", "eval_count": 3, "prompt_eval_count": 4,
                  "total_duration": 1000000000, "load_duration": 2, "eval_duration": 3}
        with patch.object(server, "ollama", return_value=result):
            body = json.dumps({"model": "tiny", "prompt": "Answer", "output_limit": 128}).encode()
            request = Request(self.base + "/api/runs", data=body,
                              headers={"Content-Type": "application/json"}, method="POST")
            with urlopen(request) as response:
                run = json.loads(response.read())
        self.assertEqual(run["response"], "42")
        self.assertEqual(run["eval_count"], 3)
        self.assertEqual(self.get_json("/api/runs")["runs"][0]["id"], run["id"])

    def test_run_rejects_out_of_range_token_limit(self):
        body = json.dumps({"model": "tiny", "prompt": "Answer", "output_limit": 5000}).encode()
        request = Request(self.base + "/api/runs", data=body,
                          headers={"Content-Type": "application/json"}, method="POST")
        with self.assertRaises(Exception) as caught:
            urlopen(request)
        self.assertEqual(caught.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
