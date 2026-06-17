"""Smoke tests for the v0.2-02 team static-file routes.

Locks in the v0.1.0 P0 fix: GET /static/team-kanban.html and
GET /static/team-detail.html must return 200 with the expected
HTML title, and the chat-proxy / healthz / data.json routes must
remain unaffected (regression guard).
"""
import http.server
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

# Make the worktree's src/ importable when pytest is run from the repo root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from hermes_dashboard import dashboard_server  # noqa: E402


def _free_port():
    s = http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
    port = s.server_address[1]
    s.server_close()
    return port


class _SilentHandler(dashboard_server.Handler):
    def log_message(self, *a, **k):
        pass


class TestTeamStaticRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = _free_port()
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", cls.port), _SilentHandler)
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()
        time.sleep(0.2)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def _get(self, path):
        url = f"http://127.0.0.1:{self.port}{path}"
        try:
            r = urllib.request.urlopen(url, timeout=3)
            return r.status, r.read(), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            return e.code, b"", e.headers.get("Content-Type", "")

    def test_static_team_kanban_returns_200(self):
        status, body, ct = self._get("/team-kanban.html")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ct)
        # Sanity check: file is the actual kanban HTML, not a 404 page.
        self.assertIn(b"<title>", body)
        # Title contains "任务看板" (kanban) in UTF-8
        self.assertIn(b"\xe4\xbb\xbb\xe5\x8a\xa1\xe7\x9c\x8b\xe6\x9d\xbf", body)
        # The kanban page references /teams.json to populate the team dropdown
        self.assertIn(b"/teams.json", body)
        self.assertGreater(len(body), 1000)

    def test_static_team_detail_returns_200(self):
        status, body, ct = self._get("/team-detail.html")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ct)
        self.assertIn(b"<title>", body)
        # Title contains "团队详情" (team detail) in UTF-8
        self.assertIn(b"\xe5\x9b\xa2\xe9\x98\x9f\xe8\xaf\xa6\xe6\x83\x85", body)
        # Detail page references /teams/{slug}.json for hydration
        self.assertIn(b"/teams/", body)
        self.assertGreater(len(body), 1000)

    def test_dashboard_root_still_works(self):
        status, body, ct = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ct)
        self.assertGreater(len(body), 1000)

    def test_chat_route_still_works(self):
        status, _, _ = self._get("/chat")
        self.assertEqual(status, 200)

    def test_data_json_still_works(self):
        status, body, ct = self._get("/data.json")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ct)
        self.assertIn(b'"profiles"', body)

    def test_healthz_still_works(self):
        status, body, _ = self._get("/healthz")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"ok")


if __name__ == "__main__":
    unittest.main()
