from contextlib import contextmanager
from datetime import datetime, timezone
import http.client
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))

from dashboard import create_server, render
from storage import locked_state


@contextmanager
def running_server(root):
    with create_server(root, 0) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()


def request(port, method="GET", path="/", headers=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        connection.request(method, path, headers=headers or {})
        response = connection.getresponse()
        return response.status, dict(response.getheaders()), response.read().decode("utf-8")
    finally:
        connection.close()


class DashboardTests(unittest.TestCase):
    def test_render_dependencies_staleness_and_escaped_metadata(self):
        page = render(
            {
                "issues": [
                    {"id": "EXPORT-01", "title": "<script>CSV</script>", "status": "review",
                     "parentId": "PLAN", "blockedBy": ["DEP-1", "DEP-2", "DEP-3"],
                     "url": "javascript:alert(1)",
                     "acceptance": "hidden text"},
                    {"id": "DEP-1", "status": "done", "blockedBy": [],
                     "url": "https://example.org/dep"},
                    {"id": "DEP-3", "status": "blocked", "blockedBy": []},
                ],
                "workers": [{"id": "worker-a", "status": "active", "card": "EXPORT-01"}],
                "events": [{"type": "slice_started", "card": "EXPORT-01", "at": "2025-01-01T00:00:00Z",
                            "summary": "hidden text"},
                           {"type": "evidence", "card": "EXPORT-01", "kind": "focused", "revision": "abc123",
                            "report": {"path": "hidden text"}, "summary": {"passed": 3}}],
            },
            datetime(2025, 1, 3, tzinfo=timezone.utc),
        )
        for token in (
            "SliceHelm Dashboard", "Review (1)", "DEP-2 (missing)", "DEP-3 (blocked)", "Stale", "Freshness unknown",
            "&lt;script&gt;CSV&lt;/script&gt;", "worker-a", "started", "Parent PLAN", "Verification evidence", "3 passed", "abc123",
            'href="https://example.org/dep"', 'http-equiv="refresh"',
        ):
            self.assertIn(token, page)
        for token in ("<script>", "DEP-1 (done)", "javascript:", "hidden text"):
            self.assertNotIn(token, page)

    def test_loopback_server_reloads_state_without_mutating_it(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            with running_server(root) as port:
                initial = request(port)
                self.assertEqual(initial[0], 200)
                self.assertIn("No tasks", initial[2])
                self.assertFalse((root / ".delivery-kit").exists())
                with locked_state(root) as state:
                    state["issues"].append({"id": "EXPORT-01", "title": "Export orders",
                                            "status": "ready", "blockedBy": []})
                state_file = root / ".delivery-kit/state.json"
                before = state_file.read_bytes()
                status, headers, page = request(port)
                self.assertEqual(status, 200)
                self.assertEqual(headers["Cache-Control"], "no-store")
                self.assertIn("Export orders", page)
                self.assertEqual(request(port, headers={"Host": "other.example"})[0], 403)
                self.assertEqual(request(port, path="/state.json")[0], 404)
                self.assertEqual(request(port, method="POST")[0], 501)
                self.assertEqual(state_file.read_bytes(), before)
                state_file.write_bytes(b"invalid json")
                self.assertEqual(request(port)[0], 503)
