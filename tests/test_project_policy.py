"""Local policy and instruction migration against disposable projects."""
import io
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import instructions
import kit
import policy


class PolicyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path = self.root / ".delivery-kit/policy.json"

    def command(self, module, *args):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(module.run(self.root, list(args)), 0)
        return json.loads(output.getvalue())

    def test_preview_and_restore(self):
        source = self.root / "AGENTS.md"
        rule = b"TeamStaq report language = French\r\n"
        prose = b"Never publish automatically.\r\n" * 2
        source.write_bytes(rule * 2 + prose)
        preview = self.command(instructions, "reconcile", "--migrate")
        self.assertEqual(preview["migration"][0]["line"], 2)
        self.assertEqual(preview["semanticReview"][0]["topics"], ["authority"])
        self.assertEqual(len(preview["duplicates"]), 1)
        self.assertFalse(self.path.parent.exists())
        token = preview["snapshot"]
        args = ("reconcile", "--migrate", "--snapshot", token, "--apply")
        source.write_bytes(rule)
        with self.assertRaisesRegex(ValueError, "current preview"):
            self.command(instructions, *args)
        source.write_bytes(rule * 2 + prose)
        self.command(instructions, *args)
        self.assertEqual(source.read_bytes(), rule + prose)
        self.assertFalse(self.command(instructions, "audit")["migration"])
        self.command(instructions, "restore", "--snapshot", token, "--apply")
        self.assertEqual(source.read_bytes(), rule * 2 + prose)

    def test_preserve_ambiguities_gates_and_fenced_examples(self):
        rule = "TeamStaq report format = "
        source = rule + "A\n" + rule + "A\n" + rule + "B\n"
        source += "  ~~~~\nqa_merge=on\n~~~\nqa_merge=on\n~~~~\n"
        result = instructions.analyze({"AGENTS.md": source})
        self.assertEqual(len(result["review"]), 1)
        self.assertFalse(result["omitted"] or result["migration"] or result["effective"])
        gate = instructions.analyze({"AGENTS.md": "qa_merge=on"})
        self.assertEqual(gate["review"][0]["classification"], "gate-conflict")
        self.assertFalse(gate["migration"])
        source = {"AGENTS.override.md": rule + "A", "AGENTS.md": rule + "B"}
        result = instructions.analyze(source)
        self.assertEqual(result["omitted"][0]["classification"], "superseded-preference")
        self.assertFalse(result["migration"])

    def test_policy_preview_clear_and_guidance(self):
        self.assertEqual(policy.guidance(self.root, "qa", "verify"), "")
        args = ("set", "--normal-workers", "2", "--regression", "milestone", "--evidence", "fresh")
        self.assertFalse(self.command(policy, *args)["applied"])
        self.assertFalse(self.path.exists())
        self.assertTrue(self.command(policy, *args, "--apply")["applied"])
        self.assertFalse(self.command(policy, *args, "--apply")["applied"])
        self.assertIn("milestone", policy.guidance(self.root, "qa", "verify"))
        self.assertIn("cap 2", policy.guidance(self.root, "coordinator", "delegate"))
        self.assertIn("cap 2", policy.guidance(self.root, "engineering-lead", "inspect"))
        self.assertFalse(policy.guidance(self.root, "developer", "inspect"))
        self.command(policy, "set", "--clear", "normal_workers", "--communications", "concise", "--apply")
        self.assertNotIn("normal_workers", policy.load(self.root))
        self.assertIn("concise", policy.guidance(self.root, "developer", "inspect"))
        self.cli("policy", "verify")

    def test_invalid_policy_cannot_expand_authority(self):
        self.path.parent.mkdir()
        for raw in ('{"qa_merge":"on"}', '{"normal_workers":11}', '{"swarm_workers":31}',
                    '{"normal_workers":true}', '{"normal_workers":1,"normal_workers":2}',
                    '{"regression":"skip"}', '{"evidence":"none"}', '[]', ''):
            self.path.write_text(raw)
            with self.assertRaises(ValueError):
                policy.load(self.root)

    def cli(self, *args, error=None):
        with redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
            code = kit.main(["--root", str(self.root), *args])
        self.assertEqual(code, 2 if error else 0, errors.getvalue())
        if error:
            self.assertIn(error, errors.getvalue())
        else:
            return json.loads(output.getvalue())

    def record(self, card, kind="integrated"):
        (self.root / "report.xml").write_text('<testsuite tests="1"><testcase name="export"/></testsuite>')
        (self.root / "orders.txt").write_text("approved")
        return self.cli("evidence", "record", card, "--kind", kind, "--format", "junit",
                        "--report", "report.xml", "--input", "orders.txt", "--setting", "os=test")["id"]

    @patch("evidence.revision", return_value="first")
    def test_milestone_closure_and_current_evidence(self, revision):
        self.cli("init")
        self.cli("policy", "set", "--regression", "milestone", "--evidence", "fresh", "--apply")
        for card in ("S1", "S2"):
            self.cli("card", "add", card, "--title", "Export", "--acceptance", "CSV", "--milestone", "M")
        first = self.record("S1", "focused")
        second = self.record("S2")
        self.cli("card", "status", "S1", "done", error="Fresh evidence")
        self.cli("card", "status", "S1", "done", "--regression-evidence", first, error="boundary")
        self.cli("card", "status", "S1", "done", "--evidence-id", first)
        self.cli("card", "status", "S2", "done", error="Full regression")
        close = ("card", "status", "S2", "done", "--regression-evidence")
        self.cli(*close, first, error="this card")
        self.cli(*close, self.record("S2", "focused"), error="integrated")
        revision.return_value = "second"
        self.cli(*close, second, error="current HEAD")
        self.cli("evidence", "reuse", second, "--input", "orders.txt", "--setting", "os=test", error="current HEAD")
        revision.return_value = "first"
        (self.root / "orders.txt").write_text("modified")
        self.cli(*close, second, error="inputs")
        (self.root / "orders.txt").write_text("approved")
        result = self.cli(*close, second)
        self.assertEqual(result["regressionEvidence"], result["freshEvidence"])

    def test_worker_updates_and_handoff_detail(self):
        self.cli("init")
        self.cli("card", "add", "S", "--title", "Export", "--acceptance", "CSV", "--milestone", "M")
        self.cli("worker", "claim", "one", "--card", "S", "--department", "Apps",
                 "--file", "file", "--summary", "write")
        update = ("worker", "update", "one", "--summary", "testing")
        with patch("continuity.pending", return_value=True):
            self.cli(*update, error="Refresh")
        self.cli("policy", "set", "--communications", "concise", "--normal-workers", "1", "--apply")
        self.cli(*update)
        self.assertNotIn("summary", self.cli("handoff", "S")["workers"][0])
        self.cli("policy", "set", "--communications", "detailed", "--normal-workers", "0", "--apply")
        self.assertTrue(self.cli("handoff", "S")["recentEvents"])
        self.cli(*update, error="limit reached")
        self.cli("worker", "stop", "one", "--summary", "held")

    def test_slice_policy_defers_disabled_qa_to_owner(self):
        self.cli("init")
        self.cli("policy", "set", "--regression", "slice", "--evidence", "fresh", "--apply")
        self.cli("card", "add", "S", "--title", "Export", "--acceptance", "CSV")
        self.cli("card", "status", "S", "done", error="Full regression")
        settings = dict(mode="custom", features=["kanban"], tracker="markdown", github="off",
                        dashboard="off", mcp="off", graphrag="defer", qa_merge="off")
        self.path.with_name("preferences.json").write_text(json.dumps(settings))
        self.cli("card", "status", "S", "done", error="--owner-evidence")
        self.cli("card", "status", "S", "done", "--owner-evidence", "Owner reviewed export")

    def test_shared_pool_boundaries_across_cards_and_roles(self):
        self.cli("init")
        for card in ("A", "B"):
            self.cli("card", "add", card, "--title", "Export", "--acceptance", "CSV", "--milestone", "M")

        def claim(index, *flags, error=None):
            worker = f"worker{index}"
            role = ("--department", "Apps" if index % 2 else "Services") if index % 3 else ()
            return self.cli("worker", "claim", worker, "--card", "A" if index % 2 else "B",
                            "--file", worker, "--summary", "work", *role, *flags, error=error)

        for i in range(10):
            claim(i)
        claim(10, error="limit reached")
        claim(12, error="limit reached")
        swarm = ("--staffing", "swarm", "--swarm-authorized")
        for i in range(10, 30):
            self.assertEqual(claim(i, *swarm)["staffing"], "swarm")
        for card in ("A", "B"):
            self.assertEqual(len(self.cli("handoff", card)["workers"]), 15)
        claim(30, *swarm, error="limit reached")
        claim(31, *swarm, error="limit reached")
        for worker in ("worker0", "worker12"):
            self.cli("worker", "update", worker, "--summary", "progress")
        self.cli("worker", "stop", "worker0", "--summary", "done")
        claim(30, error="limit reached")
        claim(30, *swarm)

    def test_lower_shared_limits_and_optional_roles(self):
        self.command(policy, "set", "--normal-workers", "1", "--swarm-workers", "2", "--apply")
        settings = dict(mode="orchestrator", tracker="markdown", github="off", dashboard="off",
                        mcp="on", graphrag="defer", qa_merge="off")
        self.path.with_name("preferences.json").write_text(json.dumps(settings))
        self.cli("init")
        self.cli("task", "add", "T", "--title", "Fix export", "--acceptance", "Download rows")

        def claim(worker, *extra, error=None):
            self.cli("worker", "claim", worker, "--task", "T", "--file", worker,
                     "--summary", "fix", *extra, error=error)

        claim("one")
        claim("two", "--department", "apps", error="limit reached")
        claim("three", "--department", "Services", error="limit reached")
        claim("three", "--department", "qa", error="qa is disabled")
        swarm = ("--staffing", "swarm")
        claim("two", *swarm, error="explicit owner")
        claim("two", *swarm, "--swarm-authorized")
        claim("four", *swarm, "--swarm-authorized", error="limit reached")
        self.cli("worker", "update", "one", "--summary", "working")
        self.cli("worker", "update", "two", "--summary", "working")
