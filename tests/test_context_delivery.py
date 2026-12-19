"""Integration boundaries for conservative role packets and incremental delivery."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/software-delivery-kit/runtime"))
import context
import context_delta
import kit
import preferences
import storage


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        directory = storage.prepare_state_directory(self.root)
        self.path = directory / "state.json"
        self.state = storage.empty_state()
        self.state["issues"] = [
            dict(id="P", status="review", milestone="M", title="Feature"),
            *[dict(id=f"P-{i}", parentId="P", status="review", milestone="M", title=f"Case {i}")
              for i in range(20)]]
        self.save()
        for path in ("AGENTS.md", "department-delegation", "verification-evidence"):
            if path != "AGENTS.md":
                path = f".agents/skills/{path}/SKILL.md"
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / path).read_bytes())
        from contextlib import closing
        with closing(context.store.connect(self.root)) as db:
            context.refresh(db, self.root, ["AGENTS.md",
                ".agents/skills/department-delegation/SKILL.md", ".agents/skills/verification-evidence/SKILL.md"])
        self.args = dict(role="qa", scope="P", operation="ready_for_review", task="Check export")

    def save(self):
        self.path.write_text(json.dumps(self.state), encoding="utf8")

    def query(self, **kwargs):
        return context.query(self.root, "get_context", self.args | kwargs, readonly=False)

    def test_full_cache_and_edited_skill(self):
        short = self.query()
        self.assertFalse(short["decision"]["blocked"])
        self.assertTrue(short["passages"][-1]["derivedFrom"])
        full = self.query(delivery="full", retained=short["kernelReceipt"])
        self.assertTrue(full["cacheHit"])
        self.assertNotIn("decision", full)
        self.assertGreater(full["estimatedTokens"], short["estimatedTokens"])
        self.assertIn("AGENTS.md", [p["path"] for p in full["passages"]])
        path = self.root / ".agents/skills/verification-evidence/SKILL.md"
        with path.open("a", encoding="utf8") as stream:
            stream.write("\nOnly use a disposable project.")
        changed = self.query()
        self.assertNotIn("decision", changed)
        self.assertIn("Only use a disposable project.", str(changed["passages"]))

    def test_child_inherits_parent_hold_even_when_retained(self):
        first = self.query(scope="P-2", recipient="lead")
        self.state["coordination"] = {"checkpoints": {"P": {"holds": ["Wait for approval"]}}}
        self.save()
        held = self.query(scope="P-2", recipient="lead", retained=first["kernelReceipt"],
                          live_receipt=first["liveReceipt"], delivery="compact")
        self.assertTrue(held["decision"]["blocked"])
        self.assertEqual(held["live"]["checkpoint"]["inheritedHolds"]["P"], ["Wait for approval"])
        self.assertNotIn("kernelReused", held)
        self.assertNotIn("liveDelta", held)

    def test_linear_scope_without_mirror_on_both_transports(self):
        settings = dict(tracker="linear", github="off", dashboard="off", mcp="on", graphrag="defer")
        path = self.path.with_name("preferences.json")
        path.write_text(json.dumps(settings))
        self.state["issues"] = []
        self.state["coordination"] = {"checkpoints": {"APP-42": {"holds": ["Pause"]}}}
        self.save()
        args = dict(role="pm", recipient="project-management-linear", task="Verify issue",
                    scope="APP-42", operation="ready_for_review")
        for result in (kit._tool_call(self.root, {"name": "get_context", "arguments": args}, {}),
                       self.query(**args), self.query(**args, delivery="full")):
            self.assertEqual(result["live"]["scope"], "APP-42")
            self.assertNotIn("register", result["live"])
            self.assertNotIn("liveReceipt", result)
            self.assertEqual(result["live"]["checkpoint"]["holds"], ["Pause"])
            self.assertIn("Linear", result["live"]["checkpoint"]["required"])
            self.assertNotIn("decision", result)
        self.assertEqual(json.loads(self.path.read_text()), self.state)
        path.write_text(json.dumps(dict(settings, tracker="markdown")))
        with self.assertRaisesRegex(ValueError, "Expected one card"):
            self.query(**args)

    def test_linear_mirror_is_local_information_only(self):
        self.path.with_name("preferences.json").write_text(json.dumps(dict(
            tracker="linear", github="off", dashboard="off", mcp="on", graphrag="defer")))
        result = self.query(recipient="lead")
        self.assertTrue(result["live"]["register"])
        follow = self.query(recipient="lead", live_receipt=result["liveReceipt"])
        self.assertIn("Linear", follow["liveDelta"]["checkpoint"]["required"])
        self.assertNotIn("decision", result)

    def test_full_and_delta_transports(self):
        for readonly in (False, True):
            session = {}
            def send(**kw):
                args = self.args | {"operation": "design", "recipient": "lead"} | kw
                if readonly:
                    return kit._tool_call(self.root, {"name": "get_context", "arguments": args}, session)
                return self.query(**args)
            first = send()
            self.state["issues"][3]["status"] = "done" if readonly else "in_progress"
            self.state["coordination"] = {"checkpoints": {"P": {"holds": ["Pause"]}}}
            self.save()
            follow = send(live_receipt=first["liveReceipt"])
            self.assertIn("liveDelta", follow)
            identity = [str(self.root), "P", "qa", sorted([*preferences.FEATURES, "workflow:" + first["workflowRevision"]]), "lead"]
            restored = context_delta.restore(first["live"], follow["liveDelta"], identity,
                                             first["liveReceipt"], follow["liveReceipt"])
            self.assertEqual(context.live_context(self.state, "P"), restored)
            self.assertIn("live", send(live_receipt=first["liveReceipt"], recipient="other"))
            if readonly:
                session.clear()
                self.assertIn("live", send(live_receipt=first["liveReceipt"]))

    def test_compact_reversible_and_invalid_options(self):
        packet = self.query(delivery="compact")
        decoded = [p if isinstance(p, dict) else dict(
            path=packet["sources"][p[0]][0], revision=packet["sources"][p[0]][1],
            start_line=p[1], end_line=p[2], mandatory=p[3], text=p[4]) for p in packet["passages"]]
        self.assertEqual(decoded, self.query()["passages"])
        for args in (dict(delivery="briefest"), dict(retrieval="silent"), dict(live_receipt="missing")):
            with self.assertRaises(ValueError):
                self.query(**args)
