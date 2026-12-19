import io
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import diagnostics
import kit
import storage


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.local = self.root / ".delivery-kit"

    def configure(self, **overrides):
        with storage.locked_state(self.root):
            pass
        settings = dict(tracker="markdown", github="off", mcp="off", dashboard="off",
                        graphrag="defer", qa_merge="off")
        settings.update(overrides)
        (self.local / "preferences.json").write_text(json.dumps(settings))
        (self.root / "AGENTS.md").write_text("Mandatory project rules")
        (self.root / "TEAMSTAQ-CARDS.md").write_text("# Board")

    def cli(self, *args):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(0, diagnostics.run(self.root, list(args)))
        return json.loads(output.getvalue())

    def snapshot(self):
        return {p: p.read_bytes() if p.is_file() else None for p in self.root.rglob("*")}

    def test_readonly_empty_and_corrupt(self):
        self.assertEqual("incomplete", diagnostics.health(self.root)["status"])
        self.assertFalse(self.cli("metrics")["enabled"])
        self.assertFalse(self.cli("optimize")["applied"])
        self.assertEqual({}, self.snapshot())
        self.configure()
        (self.local / "state.json").write_text("{")
        (self.local / "context.db").write_text("broken")
        (self.local / "knowledge.json").write_text("{")
        before = self.snapshot()
        health = diagnostics.health(self.root)
        for key in ("tracker", "context", "knowledge"):
            self.assertEqual("unreadable", health[key]["status"])
        self.assertEqual(before, self.snapshot())
        (self.local / "preferences.json").write_text("{")
        self.assertEqual("incomplete", diagnostics.health(self.root)["status"])

    def test_claims_dependencies_holds_and_instruction_conflict(self):
        self.configure()
        (self.root / "AGENTS.md").write_text("github=on")
        with storage.locked_state(self.root) as state:
            state["issues"] = [dict(id="A", status="in_progress", blockedBy=["X"])]
            state["workers"] = [dict(id=i, status="active", card="Y", files=[path], resources=[])
                                for i, path in (("one", "app"), ("two", "app/lib"))]
            state["coordination"] = {"checkpoints": {"A": {"holds": ["private reason"]}}}
        before = self.snapshot()
        report = diagnostics.health(self.root)
        self.assertEqual("degraded", report["status"])
        self.assertEqual(1, report["instructions"]["review"])
        self.assertEqual("missing", report["context"]["status"])
        self.assertNotIn("private reason", json.dumps(report))
        tracker = report["tracker"]
        for k in ("unowned", "brokenLinks", "holds"):
            self.assertEqual(["A"], tracker[k])
        self.assertEqual([["one", "two"]], tracker["overlaps"])
        self.assertEqual(["one", "two"], tracker["orphanClaims"])
        self.assertEqual(before, self.snapshot())

    def test_disabled_settings_and_mcp_config_never_executes(self):
        self.configure(mode="custom", features=[])
        (self.root / ".codex").mkdir()
        path = self.root / ".codex/config.toml"
        path.write_text("bad TOML")
        report = diagnostics.health(self.root)
        self.assertEqual("ready", report["status"])
        self.assertNotIn("context", report)
        self.assertNotIn("knowledge", report)
        self.assertEqual("disabled", report["tracker"]["source"])
        self.assertEqual("disabled", report["mcp"]["configuration"])
        self.configure(mcp="on")
        runtime = self.local / "runtime/kit.py"
        runtime.parent.mkdir()
        runtime.write_text("raise Exception()")
        args = json.dumps([str(runtime), "--root", str(self.root), "mcp"])
        path.write_text('[mcp_servers.teamstaq]\ncommand="untrusted"\nargs=' + args)
        server = diagnostics.health(self.root)["mcp"]
        self.assertEqual("configured" if sys.version_info >= (3, 11) else "unverified", server["configuration"])
        self.assertIsNone(server["reachable"])
        self.assertNotIn("untrusted", json.dumps(server))

    def test_optimize_cites_sources_and_preserves_content(self):
        text = "private " * 15
        (self.root / "AGENTS.md").write_text(text + "\n" + text)
        before = self.snapshot()
        report = self.cli("optimize", "--budget", "10")
        self.assertGreater(report["estimatedInstructionTokens"], 10)
        self.assertEqual(2, report["findingsCount"])
        self.assertNotIn("private", json.dumps(report))
        self.assertEqual(before, self.snapshot())

    def test_opt_in_optimization_keeps_gates_examples_prose_and_restores_exact_bytes(self):
        self.configure()
        path = self.root / "AGENTS.md"
        declaration = b"TeamStaq report format = compact\r\n"
        other = (b"Never bypass approval.\r\n" * 2 + b"github=off\r\n" * 2
                 + b"```\r\n" + declaration * 2 + b"```\r\n")
        path.write_bytes(declaration * 2 + other)
        before = self.snapshot()
        preview = self.cli("optimize")
        self.assertEqual(1, preview["automaticCount"])
        self.assertEqual(before, self.snapshot())
        token = preview["snapshot"]
        result = self.cli("optimize", "--apply", "--snapshot", token)
        self.assertTrue(result["applied"])
        self.assertLess(result["estimatedAfterTokens"], result["estimatedInstructionTokens"])
        self.assertEqual(declaration + other, path.read_bytes())
        self.assertEqual(0, self.cli("optimize")["automaticCount"])
        path.write_bytes(declaration + other + b"local edit")
        with self.assertRaises(ValueError):
            self.cli("optimize", "--restore", token)
        self.assertTrue(path.read_bytes().endswith(b"local edit"))
        path.write_bytes(declaration + other)
        self.cli("optimize", "--restore", token)
        self.assertEqual(declaration * 2 + other, path.read_bytes())

    def test_optimization_refuses_stale_preview_and_conflicts(self):
        self.configure()
        path = self.root / "AGENTS.md"
        path.write_text("TeamStaq report language = English\n" * 2)
        token = self.cli("optimize")["snapshot"]
        path.write_text(path.read_text() + "github=on\n")
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.cli("optimize", "--apply", "--snapshot", token)
        current = self.cli("optimize")
        self.assertEqual(0, current["automaticCount"])
        with self.assertRaises(ValueError):
            self.cli("optimize", "--apply", "--snapshot", current["snapshot"])
        with self.assertRaises(ValueError):
            self.cli("optimize", "--auto")
        self.assertEqual(before, self.snapshot())

    def test_automatic_cleanup_is_one_shot_reversible_and_idempotent(self):
        self.configure()
        path = self.root / "AGENTS.md"
        pref = "TeamStaq report format = short\n"
        prose = "Never merge before review.\n" * 2
        path.write_text(pref * 2 + prose)
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(0, kit.main(["--root", str(self.root), "optimize", "--auto"]))
        applied = json.loads(output.getvalue())
        self.assertTrue(applied["applied"])
        self.assertEqual(pref + prose, path.read_text())
        before = self.snapshot()
        self.assertFalse(self.cli("optimize", "--auto")["applied"])
        self.assertEqual(before, self.snapshot())
        self.cli("optimize", "--restore", applied["snapshot"])
        self.assertEqual(pref * 2 + prose, path.read_text())

    def test_optimization_rolls_back_partial_write(self):
        self.configure()
        files = [self.root / "AGENTS.override.md", self.root / "AGENTS.md"]
        for path, key in zip(files, ["language", "format"]):
            path.write_text(f"TeamStaq report {key} = short\n" * 2)
        old = [p.read_bytes() for p in files]
        token = self.cli("optimize")["snapshot"]
        replace = diagnostics.instructions.replace_source

        def fail_second(path, before, after):
            if path == files[1]:
                raise OSError("simulated failure")
            replace(path, before, after)

        with patch.object(diagnostics.instructions, "replace_source", side_effect=fail_second):
            with self.assertRaises(OSError):
                self.cli("optimize", "--apply", "--snapshot", token)
        self.assertEqual(old, [p.read_bytes() for p in files])

    def test_opt_in_aggregate_privacy_and_reset(self):
        full = dict(passages=[dict(text="private", mandatory=True)])
        delivered = dict(kernelReused=True, liveDelta={}, cacheHit=True)
        diagnostics.record_context(self.root, full, delivered)
        self.assertEqual({}, self.snapshot())
        with self.assertRaises(ValueError):
            self.cli("metrics", "add", "--prompts", "1")
        self.cli("metrics", "enable")
        self.assertTrue(diagnostics.enabled(self.root))
        diagnostics.record_context(self.root, full, delivered)
        report = self.cli("metrics", "add", "--prompts", "5", "--corrections", "1", "--input-tokens", "350")
        self.assertEqual(1, report["observed"]["kernel-reuses"])
        self.assertEqual(1, report["observed"]["live-deltas"])
        self.assertEqual(2, report["estimatedTokens"]["instructions"])
        self.assertEqual({"input-tokens": 350, "output-tokens": None}, report["reportedModelTokens"])
        self.assertEqual(5, report["reported"]["prompts"])
        self.assertNotIn("private", (self.local / "metrics.json").read_text())
        with self.assertRaises(ValueError):
            self.cli("metrics", "add", "--corrections", "-1")
        self.cli("metrics", "disable")
        diagnostics.record_context(self.root, full, delivered)
        self.assertEqual(1, self.cli("metrics")["observed"]["requests"])
        self.assertIsNone(self.cli("metrics", "reset")["reported"]["prompts"])

    def test_unsafe_counters_rejected(self):
        self.cli("metrics", "enable")
        path = self.local / "metrics.json"
        path.rename(self.root / "owner")
        path.mkdir()
        before = self.snapshot()
        self.assertFalse(diagnostics.enabled(self.root))
        with self.assertRaises(ValueError):
            self.cli("metrics", "reset")
        with redirect_stderr(io.StringIO()):
            diagnostics.record_context(self.root, {}, {})
        self.assertEqual(before, self.snapshot())

    def test_cli_collects_only_after_consent_and_readonly_calls_never_count(self):
        self.configure(mcp="on")
        args = dict(task="Read instructions", role="qa")
        diagnostics.context.initialize(self.root)
        diagnostics.context.query(self.root, "get_context", args, readonly=False)
        self.assertFalse((self.local / "metrics.json").exists())
        self.cli("metrics", "enable")
        diagnostics.context.query(self.root, "get_context", args, readonly=False)
        before = self.snapshot()
        kit._tool_call(self.root, {"name": "get_context", "arguments": args})
        self.assertEqual(before, self.snapshot())
        self.assertEqual(1, self.cli("metrics")["observed"]["requests"])
        (self.local / "metrics.lock").mkdir()
        with redirect_stderr(io.StringIO()):
            diagnostics.context.query(self.root, "get_context", args, readonly=False)
        self.assertEqual(1, self.cli("metrics")["observed"]["requests"])
        (self.local / "metrics.lock").rmdir()
        self.assertTrue(self.cli("metrics", "reset")["enabled"])
        with redirect_stdout(io.StringIO()) as output:
            diagnostics.context.run(self.root, ["metrics"])
        self.assertEqual([], json.loads(output.getvalue()))
        self.assertEqual("ready", diagnostics.context.query(self.root, "get_index_health", {})["status"])
