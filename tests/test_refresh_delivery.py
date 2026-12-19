"""A local context read delivers instructions but never attests host activity."""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import context
import continuity
import storage


class RefreshDeliveryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.rules = self.root / "AGENTS.md"
        self.rules.write_text("# Rules\nKeep holds.")
        with storage.locked_state(self.root) as state:
            state["holds"] = {"A": "wait"}
        self.rows = [dict(id="primary", kind="coordinator", thread="private1", status="active")]
        self.adopt()

    def cli(self, *args):
        with redirect_stdout(io.StringIO()):
            continuity.run(self.root, args)

    def adopt(self):
        data = {"project": str(self.root), "members": self.rows}
        (self.root / "roster.json").write_text(json.dumps(data))
        self.cli("adopt", "--file", "roster.json")

    def query(self, recipient="primary", readonly=False, **kwargs):
        args = dict(role="coordinator", task="Review scope", recipient=recipient, **kwargs)
        return context.query(self.root, "get_context", args, readonly=readonly)

    def ack(self, packet, recipient="primary"):
        self.cli("ack", "--id", recipient, "--revision", packet["revision"], "--receipt", packet["receipt"])

    def test_cache_isolation_and_explicit_confirmation(self):
        before = storage.read_state(self.root)
        first = self.query()["refresh"]
        self.assertTrue(first["reload"])
        self.assertEqual(first, self.query(readonly=True)["refresh"])
        second = self.query("other", readonly=True)
        self.assertTrue(second["cacheHit"])
        self.assertNotIn("refresh", second)
        self.assertNotIn("private", json.dumps(second))
        self.assertNotIn("refresh", self.query("unregistered"))
        self.assertEqual(before, storage.read_state(self.root))
        with self.assertRaises(ValueError):
            self.ack(first, "other")
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.ack(dict(first, receipt="unverified"))
        self.assertTrue(continuity.pending(self.root, "primary"))
        self.ack(first)
        self.assertNotIn("refresh", self.query())
        self.assertFalse(continuity.pending(self.root, "other"))

    def test_changed_rules_and_stale_reply(self):
        self.ack(self.query()["refresh"])
        old = self.query()["kernelReceipt"]
        self.rules.write_text("# Rules\nRespect the new hold.")
        packet = self.query(retained=old, delivery="compact")
        self.assertNotIn("kernelReused", packet)
        self.assertIn("Respect the new hold", str(packet["passages"]))
        change = packet["refresh"]
        self.assertEqual(change["changed"], ["AGENTS.md"])
        self.assertFalse(change["reload"])
        self.assertNotIn("refresh", self.query("other"))
        self.rules.write_text("# Rules\nRetain local evidence.")
        with self.assertRaisesRegex(ValueError, "revision"):
            self.ack(change)
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.ack(dict(change, revision=continuity.revision(self.root)))
        self.assertTrue(continuity.pending(self.root, "primary"))
        self.assertEqual(storage.read_state(self.root)["holds"], {"A": "wait"})

    def test_ephemeral_specialists_load_current_rules_without_registration(self):
        before = storage.read_state(self.root)
        for role in ("implementation-worker", "qa", "pm"):
            args = dict(role=role, task="Review scope", recipient=role + "-temporary")
            result = context.query(self.root, "get_context", args, readonly=False)
            self.assertNotIn("refresh", result)
            self.assertIn("Keep holds.", str(result["passages"]))
        self.assertEqual(storage.read_state(self.root), before)
