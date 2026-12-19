import argparse
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import continuity
import storage
import workflow


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.directory = self.root / ".delivery-kit"
        self.state = self.directory / "state.json"
        with storage.locked_state(self.root) as state:
            state.update(holds={"A": "wait"}, assignments={"A": {"owner": "dev"}})
        self.rows = [
            dict(id="main", kind="coordinator", thread="host1", status="active"),
            dict(id="web", kind="department", thread="host2", status="active"),
            dict(id="dev", kind="worker", thread="host3", status="active", department="web"),
            dict(id="paused", kind="worker", thread="host4", status="paused", department="web"),
            dict(id="qa", kind="department", thread="host5", status="inactive"),
        ]

    def cli(self, *args):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(continuity.run(self.root, list(args)), 0)
        self.assertNotIn("host3", output.getvalue())
        return json.loads(output.getvalue())

    def adopt(self, rows=None):
        payload = {"project": str(self.root), "members": self.rows if rows is None else rows}
        (self.root / "roster.json").write_text(json.dumps(payload))
        return self.cli("adopt", "--file", "roster.json")

    def ack(self, member, revision):
        return self.cli("ack", "--id", member, "--revision", revision)

    def test_plan_and_receipts_preserve_work(self):
        before = storage.read_state(self.root)
        report = self.adopt()
        self.assertEqual(report["pending"], ["dev", "main", "web"])
        self.assertEqual(report["deferred"], ["paused", "qa"])
        self.assertFalse(continuity.pending(self.root, "other"))
        self.assertTrue(continuity.pending(self.root, "dev"))
        for member in ("other", "paused", "qa"):
            with self.assertRaises(ValueError):
                self.ack(member, report["revision"])
        updated = self.ack("dev", report["revision"])
        self.assertEqual(updated["acknowledged"], ["dev"])
        self.assertFalse(continuity.pending(self.root, "dev"))
        continuity.require_current(self.root, "dev")
        timestamp = self.state.stat().st_mtime_ns
        self.assertEqual(updated, self.adopt())
        self.assertEqual(updated, self.cli())
        self.assertEqual(updated, self.cli("status"))
        self.assertEqual(timestamp, self.state.stat().st_mtime_ns)
        after = storage.read_state(self.root)
        del after["continuity"]
        self.assertEqual(before, after)
        (self.root / "AGENTS.md").write_text("new instructions")
        self.assertTrue(continuity.pending(self.root, "dev"))
        with self.assertRaises(ValueError):
            self.ack("dev", report["revision"])

    def test_revision_tracks_sources_only(self):
        previous = continuity.revision(self.root)
        for name in ("AGENTS.md", ".agents/skills/qa/SKILL.md", ".agents/skills/qa/references/r.md",
                     "AGENTS.software-delivery-kit.md", ".delivery-kit/project-profile.json", ".delivery-kit/preferences.json",
                     ".delivery-kit/policy.json", ".delivery-kit/runtime/kit.py"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("one")
            current = continuity.revision(self.root)
            self.assertNotEqual(previous, current)
            path.write_text("two")
            previous = continuity.revision(self.root)
            self.assertNotEqual(current, previous)
        (self.root / "README.md").write_text("unrelated")
        self.assertEqual(previous, continuity.revision(self.root))

    def test_reactivation_drops_old_receipt(self):
        rev = self.adopt()["revision"]
        self.ack("dev", rev)
        self.adopt([dict(self.rows[2], status="paused")])
        self.assertTrue(continuity.pending(self.root, "dev"))
        self.assertIn("dev", self.adopt([self.rows[2]])["pending"])

    def test_workflow_claim_checks_registered_recipient_first(self):
        self.adopt()
        parser = argparse.ArgumentParser()
        workflow.register(parser.add_subparsers(dest="command"))
        args = parser.parse_args(["worker", "claim", "dev", "--card", "A", "--file", "a",
                                  "--summary", "write"])
        with self.assertRaisesRegex(ValueError, "Refresh the registered worker"):
            workflow.execute(self.root, args)
        self.assertEqual(storage.read_state(self.root)["workers"], [])

    def test_rejects_forged_or_conflicting_import_atomically(self):
        self.adopt()
        before = self.state.read_bytes()
        for row in (dict(self.rows[0], thread="other"), dict(self.rows[1], ack="made-up"),
                    dict(self.rows[2], id="new"), dict(self.rows[2], id="new", thread="new", department="none"),
                    dict(self.rows[0], id="main2", thread="other")):
            with self.assertRaises(ValueError):
                self.adopt([dict(self.rows[2], status="paused"), row])
            self.assertEqual(before, self.state.read_bytes())

    def test_refresh_delta_and_claim_aliases(self):
        rev = self.adopt()["revision"]
        self.assertTrue(continuity.pending(self.root, "DEV"))
        self.ack("dev", rev)
        parser = argparse.ArgumentParser()
        workflow.register(parser.add_subparsers(dest="command"))
        args = parser.parse_args(["worker", "claim", "dev", "--department", "other",
                                  "--card", "A", "--file", "a", "--summary", "write"])
        with self.assertRaisesRegex(ValueError, "Department must match"):
            workflow.execute(self.root, args)
        (self.root / "AGENTS.md").write_text("new policy")
        update = next(u for u in self.cli()["updates"] if "dev" in u["recipients"])
        self.assertEqual(update["changed"], ["AGENTS.md"])

    def test_copied_worktree_is_not_authority(self):
        self.adopt()
        with tempfile.TemporaryDirectory() as other:
            copy = Path(other).resolve()
            shutil.copy(self.root / "roster.json", copy)
            with storage.locked_state(copy):
                pass
            with self.assertRaisesRegex(ValueError, "worktree"):
                continuity.run(copy, ["adopt", "--file", "roster.json"])
            shutil.copy(self.state, copy / ".delivery-kit")
            with self.assertRaisesRegex(ValueError, "worktree"):
                continuity.health(copy)
            self.assertNotEqual(continuity.revision(copy), continuity.revision(self.root))

    def test_lazy_suggestions_and_mode_gates(self):
        (self.root / "package.json").touch()
        before = self.state.read_bytes()
        self.assertIn("web", self.cli("recommend")["suggested"])
        self.assertEqual(before, self.state.read_bytes())
        self.adopt()
        self.assertIn("web", self.cli("recommend")["reuse"])
        settings = dict(mode="orchestrator", tracker="markdown", github="off", dashboard="off",
                        mcp="off", graphrag="defer", qa_merge="off")
        prefs = self.directory / "preferences.json"
        prefs.write_text(json.dumps(settings))
        self.assertNotIn("qa", self.cli("recommend")["reuse"])
        with self.assertRaisesRegex(ValueError, "qa is disabled"):
            self.adopt([dict(self.rows[4], status="active")])
        prefs.write_text(json.dumps(dict(settings, mode="custom", features=[])))
        with self.assertRaisesRegex(ValueError, "orchestration is disabled"):
            self.cli("plan")
        self.assertEqual(continuity.health(self.root)["pending"], [])
