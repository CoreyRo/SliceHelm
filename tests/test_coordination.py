import argparse
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import coordination
import storage
import workflow


class CoordinationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        with storage.locked_state(self.root):
            pass
        self.parser = argparse.ArgumentParser()
        workflow.register(self.parser.add_subparsers(dest="command"))
        self.add("S", "--milestone", "M1")
        self.add("A", "--parent", "S")
        self.add("B", "--parent", "S")

    def test_milestone_gate_and_repair(self):
        self.add("LEGACY")
        self.add("LEGACY.1", "--parent", "LEGACY")
        self.assertFalse(self.cli("start", "LEGACY")["started"])
        with self.assertRaisesRegex(ValueError, "milestone"):
            self.cli("worker", "claim", "w", "--card", "LEGACY.1", "--file", "a", "--summary", "write")
        self.coord("link-milestone", "LEGACY", "M1")
        self.assertTrue(self.cli("start", "LEGACY")["started"])

    def cli(self, *args):
        return workflow.execute(self.root, self.parser.parse_args(args))

    def add(self, name, *args):
        return self.cli("card", "add", name, "--title", name, "--acceptance", "Check output", *args)

    def coord(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(coordination.run(self.root, list(args)), 0)
        return json.loads(output.getvalue())

    def test_routine_activity_retains_evidence(self):
        state = {"events": [{"type": "evidence", "id": "verified"}]}
        for _ in range(1050):
            workflow.event(state, "card_status", "A")
        self.assertEqual(len(state["events"]), 1001)
        self.assertEqual(state["events"][0]["id"], "verified")

    def test_interrupt_preserves_other_assignment_and_holds(self):
        self.coord("assign", "A", "--owner", "design", "--next", "hand off")
        self.cli("worker", "claim", "dev", "--card", "B", "--file", "b", "--summary", "write")
        self.coord("checkpoint", "S", "--scope", "S only", "--next", "compare state", "--hold", "owner paused")
        self.cli("worker", "stop", "dev", "--summary", "paused")
        self.coord("checkpoint", "S", "--scope", "S only", "--next", "owner readback")
        self.coord("feedback", "note", "--kind", "reference", "--text", "screen")
        resume = self.coord("resume", "S")
        self.assertEqual(resume["checkpoint"]["holds"], ["owner paused"])
        for command in (("start", "S"), ("card", "status", "A", "in_progress"),
                        ("worker", "claim", "new", "--card", "A", "--file", "a", "--summary", "start")):
            with self.assertRaisesRegex(ValueError, "hold"):
                self.cli(*command)
        self.coord("release", "S", "--approval", "Owner message 42 resumes S")
        self.cli("card", "status", "B", "in_progress")
        self.assertEqual([r["card"] for r in self.coord("resume", "S")["changed"]], ["B"])
        self.assertEqual(self.coord("register", "S", "--card", "A")[0]["owner"], "design")

    def test_feedback_deduplicates_and_retains_history(self):
        args = ("--kind", "defect", "--text", "caption", "--card", "A", "--reference", "shot")
        self.coord("feedback", "F1", *args)
        self.assertEqual(self.coord("feedback", "F2", *args), {"feedback": "F1", "changed": False})
        self.coord("feedback", "F2", "--kind", "design", "--text", "both captions", "--correct")
        self.coord("feedback", "F1", "--kind", "design", "--text", "withdrawn", "--retract")
        row = self.coord("feedback-show", "F2")
        self.assertEqual((row["card"], row["references"], row["retracted"]), ("A", ["shot"], True))
        self.assertEqual([old["text"] for old in row["history"]], ["caption", "both captions"])
        self.assertTrue(all(row["state"] == "backlog" for row in self.coord("register", "S")))

    def test_failed_qa_and_stale_tracker_state(self):
        self.cli("card", "status", "A", "review")
        self.coord("qa", "A", "fail", "--evidence", "qa/1")
        with self.assertRaisesRegex(ValueError, "failed QA"):
            self.cli("card", "status", "A", "done")
        self.cli("card", "status", "B", "in_progress")
        rows = self.coord("reconcile", "S")["findings"]
        self.assertEqual([r["card"] for r in rows], ["A", "B"])
        self.coord("qa", "A", "pass", "--evidence", "qa/2")
        row = self.coord("reconcile", "S", "--card", "A")["findings"][0]
        self.assertIn("tracker closure", row["findings"][0])
        self.cli("card", "status", "A", "in_progress")
        self.cli("card", "status", "A", "review")
        self.assertEqual(self.coord("reconcile", "S", "--card", "A")["findings"], [])

    def test_receipts_are_verified_batched_and_retryable(self):
        self.cli("card", "status", "A", "review")
        self.coord("receipt", "A", "review")
        self.coord("receipt", "A", "review")
        with self.assertRaisesRegex(ValueError, "disagrees"):
            self.coord("receipt", "B", "done")
        first = self.coord("receipts")
        self.assertEqual(first, self.coord("receipts"))
        self.assertEqual(first["lines"], ["A In Review"])
        self.cli("card", "status", "B", "in_progress")
        self.coord("receipt", "B", "in_progress")
        self.assertEqual(self.coord("receipts", "--ack", str(first["through"]))["lines"], ["B In Progress"])

    def test_scoped_milestone_repair_updates_both_levels(self):
        self.add("OTHER")
        self.add("LEGACY", "--parent", "OTHER")
        with self.assertRaisesRegex(ValueError, "selected slice"):
            self.coord("reconcile", "S", "--card", "LEGACY")
        self.assertEqual(len(self.coord("reconcile", "OTHER")["findings"]), 2)
        self.coord("link-milestone", "OTHER", "Release 2")
        self.assertEqual({r["milestone"] for r in self.coord("register", "OTHER")}, {"Release 2"})
        self.assertEqual(self.coord("reconcile", "OTHER")["findings"], [])
