import argparse
import importlib
import sys
import tempfile
import unittest
from pathlib import Path

RUNTIME = Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"
sys.path.insert(0, str(RUNTIME))
storage = importlib.import_module("storage")
workflow = importlib.import_module("workflow")


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        with storage.locked_state(self.root):
            pass
        self.parser = argparse.ArgumentParser()
        workflow.register(self.parser.add_subparsers(dest="command", required=True))

    def run_command(self, *args):
        return workflow.execute(self.root, self.parser.parse_args(args))

    def add(self, card, *args):
        return self.run_command("card", "add", card, "--title", card, "--acceptance", "Check", *args)

    def test_slice_start_only_changes_exact_parent(self):
        self.add("EXPORT-01", "--milestone", "Reporting")
        self.add("ACCESS-01")
        self.add("EXPORT-01.1", "--parent", "EXPORT-01", "--blocked-by", "ACCESS-01")
        self.add("EXPORT-01.2", "--parent", "EXPORT-01", "--blocked-by", "EXPORT-01.1")
        self.assertFalse(self.run_command("start", "EXPORT-01")["started"])
        with self.assertRaises(ValueError):
            self.run_command("start", "EXPORT-01.1")
        self.run_command("card", "status", "ACCESS-01", "done")
        self.assertTrue(self.run_command("start", "EXPORT-01")["started"])
        self.assertEqual(self.run_command("handoff", "EXPORT-01")["cardStatus"], {
            "EXPORT-01.1": "backlog", "EXPORT-01.2": "backlog",
        })
        with self.assertRaises(ValueError):
            self.run_command("card", "status", "EXPORT-01", "done")

    def test_claim_overlap_and_reuse(self):
        self.add("EXPORT-01", "--milestone", "Reporting")
        claim = ("--card", "EXPORT-01", "--summary", "writing")
        self.run_command("worker", "claim", "one", *claim, "--file", "src", "--resource", "build")
        for field, value in (("--file", "src/export.py"), ("--resource", "BUILD"), ("--file", "../outside")):
            with self.assertRaises(ValueError):
                self.run_command("worker", "claim", "two", *claim, field, value)
        self.run_command("worker", "stop", "one", "--summary", "done")
        self.assertEqual(self.run_command("worker", "claim", "two", *claim, "--file", "src")["status"], "active")
