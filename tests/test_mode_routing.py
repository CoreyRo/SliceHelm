"""Exercise mode boundaries through the same dispatch used by installed projects."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import kit
import storage


class ModeRoutingTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / ".delivery-kit").mkdir()
        self.configure()
        self.assertFalse(self.cli("init")["exampleAdded"])

    def configure(self, **settings):
        values = dict(mode="orchestrator", tracker="markdown", github="off", dashboard="off",
                      mcp="on", graphrag="defer", qa_merge="off")
        (self.root / ".delivery-kit/preferences.json").write_text(json.dumps(values | settings), encoding="utf-8")

    def cli(self, *args, error=None):
        with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
            code = kit.main(["--root", str(self.root), *args])
        self.assertEqual(code, 2 if error else 0, errors.getvalue())
        if error:
            self.assertIn(error, errors.getvalue())
        else:
            return json.loads(output.getvalue())

    def task(self):
        self.cli("task", "add", "T", "--title", "Fix export", "--acceptance", "Download filtered rows")

    def test_direct_task_preserves_ownership_and_returns_smoke_to_owner(self):
        self.task()
        self.cli("coordination", "assign", "T", "--owner", "Engineering", "--next", "Fix")
        claim = ["--task", "T", "--file", "export.py", "--summary", "Fix"]
        self.cli("worker", "claim", "dev", *claim)
        self.cli("worker", "claim", "other", *claim, error="overlaps")
        smoke = ["task", "smoke", "T", "fail", "--evidence", "Wrong row"]
        self.cli(*smoke, error="active")
        self.cli("worker", "stop", "dev", "--summary", "Patched")
        self.assertEqual(self.cli("handoff", "T")["next"], "smoke")
        report = self.cli(*smoke)
        self.assertEqual(report["next"], "blocked")
        self.assertEqual(report["task"]["smoke"]["evidence"], "Wrong row")
        self.assertEqual(self.cli("handoff", "T"), report)
        self.assertEqual(storage.read_state(self.root)["issues"], [])
        self.cli("worker", "claim", "dev", *claim)
        self.assertNotIn("smoke", self.cli("handoff", "T")["task"])
        self.cli("worker", "stop", "dev", "--summary", "Fixed")
        self.assertEqual(self.cli("task", "smoke", "T", "pass", "--evidence", "Filtered")["next"], "owner")

    def test_custom_qa_and_reconfiguration(self):
        self.task()
        self.configure(mode="custom", features=["orchestration", "qa", "smoke"])
        assign = ["coordination", "assign", "T", "--owner", "QA", "--next", "Verify"]
        self.cli(*assign, error="not ready")
        self.cli("task", "smoke", "T", "pass", "--evidence", "Filtered")
        self.cli(*assign)
        self.assertEqual(self.cli("handoff", "T")["next"], "qa")
        self.cli("coordination", "qa", "T", "pass", "--evidence", "Filtered")
        self.assertEqual(self.cli("handoff", "T")["next"], "owner")
        self.configure(mode="full-studio")
        self.cli("worker", "claim", "dev", "--task", "T", "--file", "a", "--summary", "fix", error="kanban")
        self.cli("coordination", "assign", "T", "--owner", "dev", "--next", "fix", error="kanban")

    def test_hold_and_disabled_routes(self):
        self.task()
        for role in ("PM", "QA Lead", "Release Management"):
            self.cli("coordination", "assign", "T", "--owner", role, "--next", "work", error="disabled")
        self.cli("worker", "claim", "qa-1", "--task", "T", "--file", "a", "--summary", "test", error="disabled")
        self.cli("coordination", "qa", "T", "pass", "--evidence", "x", error="disabled")
        self.cli("coordination", "checkpoint", "T", "--scope", "fix", "--next", "wait", "--hold", "stop")
        self.cli("task", "smoke", "T", "pass", "--evidence", "x", error="hold")
        self.assertEqual(self.cli("handoff", "T")["next"], "hold")
        self.assertEqual(self.cli("coordination", "resume", "T")["checkpoint"]["holds"], ["stop"])
        self.cli("coordination", "release", "T", "--approval", "owner resumed")
        self.cli("card", "status", "T", "done", error="disabled")
        self.cli("integrations", "status", error="disabled")
        self.cli("handoff", "preview", "T", "--mode", "release", "--target", "local",
                 "--target-id", "x", "--evidence", "x", error="disabled")

    def test_board_can_record_owner_qa_without_managed_verification(self):
        self.configure(mode="custom", features=["kanban"])
        fields = ["--title", "Export", "--acceptance", "Only filtered rows"]
        self.cli("card", "add", "A", *fields)
        self.cli("card", "add", "B", *fields, "--blocked-by", "A")
        self.cli("card", "status", "A", "review")
        self.cli("coordination", "qa", "A", "pass", "--evidence", "x", error="disabled")
        self.cli("card", "status", "A", "done", error="--owner-evidence")
        self.cli("card", "status", "B", "in_progress", error="Unfinished")
        self.cli("coordination", "checkpoint", "A", "--scope", "export", "--next", "wait", "--hold", "stop")
        done = ["card", "status", "A", "done", "--owner-evidence", "Owner verified filtered rows"]
        self.cli(*done, error="hold")
        self.cli("coordination", "release", "A", "--approval", "Owner resumed")
        self.assertEqual(self.cli(*done)["ownerEvidence"], done[-1])
        self.cli("card", "status", "B", "in_progress")
        self.assertNotIn("ownerEvidence", self.cli("card", "status", "A", "in_progress"))

    def test_custom_features_and_mcp(self):
        self.configure(mode="custom", features=["orchestration"])
        self.task()
        self.assertEqual(self.cli("handoff", "T")["next"], "owner")
        self.cli("worker", "claim", "dev", "--task", "T", "--file", "a", "--summary", "fix")
        self.cli("task", "smoke", "T", "pass", "--evidence", "x", error="disabled")
        self.cli("knowledge", "status", error="disabled")
        self.assertEqual(self.cli("context", "get-index-health")["status"], "missing")
        names = {row["name"] for row in kit._tool_catalog(self.root)}
        self.assertIn("get_rules", names)
        self.assertNotIn("search_knowledge", names)
        self.configure(mode="custom", features=["knowledge"])
        self.cli("worker", "update", "dev", "--summary", "work", error="disabled")
        self.cli("worker", "stop", "dev", "--summary", "stopped")
        self.assertEqual({row["name"] for row in kit._tool_catalog(self.root)}, names | {"search"})
        with self.assertRaisesRegex(ValueError, "Unknown"):
            kit._tool_call(self.root, {"name": "packet", "arguments": {"id": "T"}})
        self.cli("worker", "claim", "dev", "--task", "T", "--file", "a", "--summary", "fix", error="disabled")
        self.configure(mcp="off")
        self.assertEqual(kit._tool_catalog(self.root), [])
