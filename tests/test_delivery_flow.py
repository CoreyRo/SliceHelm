"""Offline acceptance through the installed-style CLI entry point."""

import http.client
import json
import re
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path


KIT = (Path(__file__).resolve().parents[1] / "plugins" / "software-delivery-kit"
       / "runtime" / "kit.py")


class DeliveryFlowTests(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory(prefix="delivery-flow-")
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.state = self.root / ".delivery-kit" / "state.json"
        (self.root / "AGENTS.md").write_bytes(b"# Existing project rules\n")
        (self.root / "requirements.md").write_bytes(
            b"# Export\nA filtered CSV contains only completed orders.\n"
        )
        (self.root / "draft.md").write_bytes(
            b"# Unapproved draft\nA filtered CSV contains all orders.\n"
        )

    def command(self, *args):
        return [sys.executable, "-B", str(KIT), *args, "--root", str(self.root)]

    def invoke(self, *args, input_text=None, exit_code=0):
        result = subprocess.run(
            self.command(*args), cwd=self.root, input=input_text,
            capture_output=True, encoding="utf-8", timeout=15,
        )
        self.assertEqual(result.returncode, exit_code, (args, result.stdout, result.stderr))
        return result.stdout

    def read(self, *args, exit_code=0):
        return json.loads(self.invoke(*args, exit_code=exit_code))

    @contextmanager
    def dashboard(self):
        log = self.root / "dashboard.log"
        with log.open("wb") as output:
            with subprocess.Popen(
                self.command("dashboard", "--port", "0"), cwd=self.root,
                stdout=output, stderr=subprocess.STDOUT,
            ) as process:
                try:
                    deadline = time.monotonic() + 10
                    while time.monotonic() < deadline:
                        message = log.read_text(encoding="utf-8")
                        address = re.search(r"http://127\.0\.0\.1:(\d+)/", message)
                        if address:
                            yield int(address.group(1))
                            return
                        if process.poll() is not None:
                            break
                        time.sleep(0.05)
                    self.fail(f"Dashboard did not start: {log.read_text(encoding='utf-8')}")
                finally:
                    if process.poll() is None:
                        process.kill()
                    process.wait(timeout=5)

    def page(self, port):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            connection.request("GET", "/")
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            self.assertIn("text/html", response.getheader("Content-Type", ""))
            return response.read().decode("utf-8")
        finally:
            connection.close()

    def search_via_mcp(self, query):
        messages = (
            {"method": "initialize", "id": 1, "params": {
                "protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "acceptance", "version": "1"},
            }},
            {"method": "notifications/initialized"},
            {"method": "tools/list", "id": 2},
            {"method": "tools/call", "id": 3, "params": {
                "name": "search", "arguments": {"query": query},
            }},
        )
        frames = "".join(json.dumps({"jsonrpc": "2.0", **request}) + "\n"
                         for request in messages)
        output = self.invoke("mcp", input_text=frames)
        replies = [json.loads(line) for line in output.splitlines()]
        self.assertEqual([reply["id"] for reply in replies], [1, 2, 3])
        self.assertIn("tools", replies[0]["result"]["capabilities"])
        search = next((tool for tool in replies[1]["result"]["tools"]
                       if tool["name"] == "search"), None)
        self.assertIsNotNone(search)
        self.assertTrue(search["annotations"]["readOnlyHint"])
        result = replies[2]["result"]
        self.assertFalse(result["isError"])
        return json.loads(result["content"][0]["text"])

    def test_local_delivery_slice(self):
        self.invoke("init", "--empty")
        self.read("card", "add", "BASE", "--milestone", "Reporting", "--title", "Confirm export format",
                  "--acceptance", "CSV columns are documented.")
        self.read("card", "add", "EXPORT-01", "--milestone", "Reporting", "--title", "Export filtered orders",
                  "--acceptance", "The downloaded CSV contains completed orders.")
        self.read("card", "add", "EXPORT-01.1", "--title", "Exercise filtered download",
                  "--acceptance", "The completed order appears in the CSV.",
                  "--parent", "EXPORT-01", "--blocked-by", "BASE")
        before = self.state.read_bytes()
        self.invoke("init")
        self.assertEqual(self.state.read_bytes(), before)
        rules = (self.root / "AGENTS.md").read_bytes()
        self.assertEqual(rules, b"# Existing project rules\n")

        blocked = self.read("start", "EXPORT-01", exit_code=2)
        self.assertFalse(blocked["started"])
        self.assertEqual(blocked["blockers"], [{
            "card": "EXPORT-01.1", "dependsOn": "BASE", "status": "backlog",
            "withinSlice": False,
        }])
        self.assertEqual(self.state.read_bytes(), before)

        self.read("knowledge", "index", "requirements.md")
        results = self.read("knowledge", "search", "filtered CSV")
        self.assertEqual([(row["path"], row["line"]) for row in results],
                         [("requirements.md", 2)])

        self.assertEqual(self.search_via_mcp("filtered CSV"), results)

        with self.dashboard() as port:
            initial_page = self.page(port)
            self.assertIn("Export filtered orders", initial_page)
            self.assertIn("Blocked by BASE (backlog)", initial_page)

            for status in ("ready", "in_progress", "review", "done"):
                self.read("card", "status", "BASE", status)
            self.assertTrue(self.read("start", "EXPORT-01")["started"])
            for status in ("in_progress", "review", "done"):
                self.read("card", "status", "EXPORT-01.1", status)
            self.read("card", "status", "EXPORT-01", "review")
            self.read("card", "status", "EXPORT-01", "done")

            handoff = self.read("handoff", "EXPORT-01")
            self.assertEqual(handoff["status"], "done")
            self.assertEqual(handoff["cardStatus"], {"EXPORT-01.1": "done"})
            self.assertEqual(handoff["blockers"], [])
            updated_page = self.page(port)
            self.assertIn("Done (3)", updated_page)
            self.assertNotIn("Blocked by BASE", updated_page)


if __name__ == "__main__":
    unittest.main()
