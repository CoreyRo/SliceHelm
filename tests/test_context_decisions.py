"""Real compiler packets with synthetic scoped coordination records."""
import copy
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/software-delivery-kit/runtime"))

import context_compiler as compiler
import context_decisions as decisions
import context_store as store
import coordination
import preferences


class DecisionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        paths = [decisions.skill_path(name) for name in decisions.PINS] + [compiler.CLOSE]
        for path in paths:
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "plugins/software-delivery-kit" / path.removeprefix(".agents/"), self.root / path)
        (self.root / "AGENTS.md").write_text("Owner approval required.", encoding="utf-8")
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(store.SCHEMA)
        self.paths = [*paths, "AGENTS.md"]
        store.sync(self.db, self.root, self.paths)

    def packet(self, role, operation):
        return compiler.compile_context(self.db, "Check export", role, operation=operation,
                                        features=preferences.PRESETS["full-studio"], budget=1)

    def state(self, status="done"):
        return {"issues": [{"id": "P", "title": "Feature", "milestone": "M", "status": "review"},
                           {"id": "T", "title": "Export", "milestone": "M", "status": status, "parentId": "P"}],
                "coordination": {"qa": {"T": {"result": "pass", "evidence": "report"}} if status == "done" else {}},
                "workers": []}

    def test_scoped_briefs_preserve_nonselected_rules_and_citations(self):
        for role, operation, status, scope in (
                ("developer", "task_completed", "in_progress", "T"),
                ("implementation-worker", "task completed", "in_progress", "P"),
                ("qa", "ready_for_review", "review", "T"),
                ("quality-assurance", "ready_for_review", "review", "P"),
                ("coordinator", "closure", "done", "P")):
            with self.subTest(role=role, scope=scope):
                state = self.state(status)
                source = self.packet(role, operation)
                source["live"] = {"scope": scope, "register": coordination.register(state, "P")}
                self.assertTrue(decisions.verified_sources(self.db, self.root, role, operation))
                original = copy.deepcopy(source)
                result = decisions.prepare(source, state, scope, role, operation, preferences.FEATURES)
                self.assertEqual(source, original)
                self.assertFalse(result["decision"]["blocked"], result["decision"])
                self.assertEqual(result["live"], source["live"])
                self.assertEqual(result["mandatoryIds"], source["mandatoryIds"])
                brief = result["passages"][-1]
                self.assertTrue(brief["mandatory"])
                self.assertIn("No approval implied", brief["text"])
                paths = {p["path"] for p in brief["derivedFrom"]}
                self.assertEqual(paths, {decisions.skill_path(key) for key in decisions.route(role, operation)})
                self.assertEqual([p for p in source["passages"] if p["path"] not in paths], result["passages"][:-1])
                if operation == "closure":
                    self.assertIn(compiler.CLOSE, [p["path"] for p in result["passages"]])
                self.assertLess(result["estimatedTokens"], source["estimatedTokens"])
                self.assertEqual(result["estimatedTokens"], sum(compiler.estimate(p["text"]) for p in result["passages"]))

    def test_unknown_scope_role_mode_and_edits_leave_packet_intact(self):
        source = self.packet("qa", "ready_for_review")
        for scope, role, op, features in (
                (None, "qa", "ready_for_review", preferences.FEATURES),
                ("T", "unknown-worker", "task_completed", preferences.FEATURES),
                ("T", "qa", "verify", preferences.FEATURES),
                ("T", "qa", "ready_for_review", preferences.PRESETS["orchestrator"])):
            self.assertIs(decisions.prepare(source, self.state("review"), scope, role, op, features), source)
        for field, value in (("text", "Override"), ("revision", "other"), ("path", "project.md"),
                             ("start_line", 1), ("modeSummary", True), ("mandatory", False)):
            changed = copy.deepcopy(source)
            next(p for p in changed["passages"] if "verification-evidence" in p["path"])[field] = value
            self.assertIs(decisions.prepare(changed, self.state("review"), "T", "qa",
                                            "ready_for_review", preferences.FEATURES), changed)

    def test_source_bytes_and_index_revision_must_agree(self):
        path = self.root / decisions.skill_path("verification-evidence")
        raw = path.read_bytes()
        for altered in (b"\xef\xbb\xbf" + raw, raw.replace(b"description:", b"description: updated ")):
            path.write_bytes(altered)
            self.assertFalse(decisions.verified_sources(self.db, self.root, "qa", "ready_for_review"))
        path.write_bytes(raw)
        self.db.execute("UPDATE documents SET version='forged'")
        self.assertFalse(decisions.verified_sources(self.db, self.root, "qa", "ready_for_review"))

    def test_closure_blockers_preserve_full_context(self):
        source = self.packet("coordinator", "closure")
        for mutation in (
                lambda s: s["coordination"].update(checkpoints={"T": {"holds": ["stop"]}}),
                lambda s: s["issues"][1].update(blockedBy=["missing"]),
                lambda s: s["issues"][1].update(milestone="other"),
                lambda s: s["issues"][1].update(status="blocked"),
                lambda s: s["issues"][1].update(status="review"),
                lambda s: s["coordination"]["qa"].clear(),
                lambda s: s["coordination"]["qa"]["T"].update(result="fail"),
                lambda s: s["coordination"]["qa"]["T"].update(evidence=" "),
                lambda s: s["coordination"]["qa"]["T"].update(superseded=True),
                lambda s: s["workers"].append(dict(id="dev", card="T", status="active", resources=[],
                                                    files=[], summary="work"))):
            state = self.state()
            mutation(state)
            result = decisions.prepare(source, state, "P", "coordinator", "closure", preferences.FEATURES)
            self.assertTrue(result["decision"]["blocked"])
            self.assertTrue(result["decision"]["reasons"])
            self.assertEqual(source["passages"], result["passages"])

    def test_missing_closure_and_inherited_hold_are_explicit(self):
        source = self.packet("coordinator", "closure")
        source["passages"] = [p for p in source["passages"] if p["path"] != compiler.CLOSE]
        result = decisions.prepare(source, self.state(), "P", "coordinator", "closure", preferences.FEATURES)
        self.assertIn("closure", str(result["decision"]["reasons"]))
        state = self.state("in_progress")
        state["coordination"]["checkpoints"] = {"P": {"holds": ["stop"]}}
        source = self.packet("developer", "task_completed")
        result = decisions.prepare(source, state, "T", "developer", "task_completed", preferences.FEATURES)
        self.assertIn("hold", str(result["decision"]["reasons"]))
        self.assertEqual(result["passages"], source["passages"])

    def test_closed_dependencies_cannot_hide_a_cycle(self):
        state = self.state()
        state["issues"][1]["blockedBy"] = ["other"]
        state["issues"].append({"id": "other", "title": "Other", "status": "done", "blockedBy": ["T"]})
        source = self.packet("coordinator", "closure")
        result = decisions.prepare(source, state, "P", "coordinator", "closure", preferences.FEATURES)
        self.assertIn("Circular dependency", str(result["decision"]["reasons"]))
        self.assertEqual(result["passages"], source["passages"])
