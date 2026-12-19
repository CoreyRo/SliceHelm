"""Existing project adoption and refresh through public entry points."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import install

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "plugins/software-delivery-kit/runtime"
sys.path.insert(0, str(RUNTIME))
import adoption


class AdoptionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.local = self.root / ".delivery-kit"
        self.entry = RUNTIME / "kit.py"

    def cli(self, *args, fails=False):
        proc = subprocess.run([sys.executable, "-B", self.entry, "--root", self.root, *args],
                              capture_output=True, text=True, timeout=25)
        if fails:
            self.assertNotEqual(proc.returncode, 0)
            return proc.stderr
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_bounded_preview_and_share(self):
        self.assertEqual(self.cli("adopt")["scenario"], "empty")
        self.assertEqual(list(self.root.iterdir()), [])
        (self.root / "apps/tower").mkdir(parents=True)
        (self.root / "apps/tower/project.godot").touch()
        (self.root / "node_modules").mkdir()
        (self.root / "node_modules/private.db").touch()
        report = self.cli("adopt")
        self.assertIn("game", report["signals"])
        self.assertNotIn("knowledge", report["signals"])
        self.assertFalse(self.local.exists())
        self.assertTrue(self.cli("adopt", "--apply")["applied"])
        self.assertFalse(self.cli("adopt", "--apply")["applied"])
        self.assertTrue(self.cli("adopt", "--share", "--apply")["created"])
        self.assertFalse(self.cli("adopt", "--share", "--apply")["created"])
        shared = self.root / ".teamstaq/project.json"
        shared.write_text('{"schema":1,"features":[],"policy":{"qa_merge":"on"}}')
        self.assertIn("Unsupported", self.cli("adopt", fails=True))
        self.assertFalse((self.local / "preferences.json").exists())

    def test_installed_refresh_and_readiness(self):
        owner = self.root / "AGENTS.md"
        owner.write_text("Keep design decisions. No public release.")
        (self.root / ".coordination").mkdir()
        existing = self.root / ".coordination/registry.json"
        existing.write_text("owner data")
        with redirect_stdout(StringIO()):
            install.setup_local(ROOT, self.root, dry_run=False)
        self.entry = self.local / "runtime/kit.py"
        self.assertEqual(self.cli("doctor")["profile"]["scenario"], "migration")
        self.assertEqual(self.cli("status")["issues"], [])
        self.assertEqual(existing.read_text(), "owner data")
        self.assertEqual(owner.read_text(), "Keep design decisions. No public release.")
        settings = dict(tracker="linear", github="off", dashboard="off", mcp="on", graphrag="defer", qa_merge="off")
        (self.local / "preferences.json").write_text(json.dumps(settings))
        self.assertEqual(self.cli("doctor", "--probe-mcp")["stdio"]["status"], "verified")
        roster = self.local / "roster.json"
        roster.write_text(json.dumps(dict(project=str(self.root), members=[
            dict(id="lead", thread="host-1", kind="coordinator", status="active")])))
        rev = self.cli("refresh", "adopt", "--file", str(roster))["revision"]
        request = ("context", "get-context", "--role", "coordinator", "--task", "plan", "--recipient", "lead")
        initial = self.cli(*request)
        self.assertTrue(initial["refreshRequired"])
        self.assertEqual(initial["refresh"]["revision"], rev)
        self.cli("refresh", "ack", "--id", "lead", "--revision", rev)
        token = self.cli(*request)["kernelReceipt"]
        self.assertTrue(self.cli(*request, "--retained", token)["kernelReused"])
        self.assertEqual(self.cli("context", "metrics"), [])
        self.cli("policy", "set", "--normal-workers", "2", "--apply")
        change = self.cli("refresh", "plan")
        self.assertEqual(change["updates"][0]["changed"], [".delivery-kit/policy.json"])
        updated = self.cli(*request, "--retained", token)
        self.assertTrue(updated["refreshRequired"])
        self.assertNotIn("kernelReused", updated)
        self.assertIn("cap 2", str(updated["passages"]))
        packet = updated["refresh"]
        self.assertEqual(packet["changed"], [".delivery-kit/policy.json"])
        confirm = ("refresh", "ack", "--id", "lead", "--revision", change["revision"], "--receipt")
        self.cli(*confirm, initial["refresh"]["receipt"], fails=True)
        self.cli(*confirm, packet["receipt"])
        self.assertNotIn("kernelReused", self.cli(*request, "--retained", token))
        self.assertEqual(self.cli("doctor")["continuity"]["pending"], [])
