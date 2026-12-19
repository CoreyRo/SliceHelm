"""Exercise recovery using only temporary project data."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import install

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "plugins/software-delivery-kit/runtime/kit.py"
life = install._trusted_module(RUNTIME, "lifecycle")


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.file = self.root / "AGENTS.md"

    def apply(self, old, new, **options):
        life.apply(self.root, [(Path("AGENTS.md"), old, new, 0o644)], **options)

    def test_preview_repeat_upgrade_repair_rollback_uninstall(self):
        self.apply(None, b"v1", preview=True)
        self.assertFalse(list(self.root.iterdir()))
        self.apply(None, b"v1")
        self.apply(b"v1", b"v2")
        self.apply(b"v2", b"v2")
        self.assertTrue(life.run(self.root, ["rollback"])["preview"])
        self.assertEqual(self.file.read_bytes(), b"v2")
        self.file.unlink()
        self.assertEqual(life.health(self.root)["drift"], ["AGENTS.md"])
        life.run(self.root, ["repair", "--apply"])
        self.assertEqual(self.file.read_bytes(), b"v2")
        life.run(self.root, ["rollback", "--apply"])
        life.run(self.root, ["rollback", "--apply"])
        self.assertEqual(self.file.read_bytes(), b"v1")
        self.file.write_bytes(b"local")
        for command in ("uninstall", "repair"):
            with self.assertRaisesRegex(ValueError, "local changes"):
                life.run(self.root, [command, "--apply"])
        self.assertEqual(self.file.read_bytes(), b"local")
        self.file.write_bytes(b"v1")
        life.run(self.root, ["uninstall", "--apply"])
        self.assertFalse(self.file.exists())
        self.assertFalse(life.health(self.root)["managed"])

    def test_older_release_and_partial_module_guards(self):
        kit = Path(".delivery-kit/runtime/kit.py")
        install._validate_workflow({kit: b"older runtime"})
        for payload in ({kit: b"import lifecycle"}, {kit: b"import instructions"},
                        {kit.with_name("policy.py"): b"partial"}):
            with self.assertRaises(install.InstallError):
                install._validate_workflow(payload)

    def test_manifest_cannot_target_unrelated_data(self):
        self.apply(None, b"v1")
        record = self.root / life.MANIFEST
        value = json.loads(record.read_bytes())
        value["files"]["../unrelated"] = value["files"]["AGENTS.md"]
        record.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "Invalid lifecycle destination"):
            life.run(self.root, ["uninstall", "--apply"])
        self.assertEqual(self.file.read_bytes(), b"v1")

    def test_interrupted_verification_and_restart(self):
        self.file.write_bytes(b"owner")

        def interrupt():
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self.apply(b"owner", b"managed", verify=interrupt)
        self.assertEqual(self.file.read_bytes(), b"owner")
        with patch.dict(life.apply.__globals__, {"_restore": interrupt_restore}):
            with self.assertRaises(OSError):
                self.apply(b"owner", b"managed", verify=interrupt)
        self.assertTrue(life.health(self.root)["interrupted"])
        life.run(self.root, ["rollback", "--apply"])
        self.assertEqual(self.file.read_bytes(), b"owner")
        self.assertFalse(life.health(self.root)["interrupted"])

    def test_rollback_after_commit_before_journal_cleanup(self):
        self.apply(None, b"old")
        publish = life._publish

        def interrupt(path, before, after):
            if path == self.root / life.JOURNAL and after is None:
                raise KeyboardInterrupt
            publish(path, before, after)

        with patch.dict(life.apply.__globals__, {"_publish": interrupt}):
            with self.assertRaises(KeyboardInterrupt):
                self.apply(b"old", b"new")
        self.assertEqual(self.file.read_bytes(), b"new")
        life.run(self.root, ["rollback", "--apply"])
        self.assertEqual(self.file.read_bytes(), b"old")
        self.assertFalse(life.health(self.root)["drift"])

    def test_real_setup_preserves_owner_config_and_state(self):
        self.file.write_bytes(b"owner")
        config = self.root / install.PROJECT_CONFIG
        config.parent.mkdir()
        config.write_bytes(b"# private setting\n")
        with redirect_stdout(StringIO()):
            install.setup_local(ROOT, self.root, dry_run=False)
        state = self.root / ".delivery-kit/state.json"
        self.assertEqual(json.loads(state.read_bytes())["issues"], [])
        saved = state.read_bytes()
        life.run(self.root, ["uninstall", "--apply"])
        self.assertEqual(config.read_bytes(), b"# private setting\n")
        self.assertEqual(self.file.read_bytes(), b"owner")
        self.assertEqual(state.read_bytes(), saved)
        self.assertFalse((self.root / install.COMPANION).exists())
        with redirect_stdout(StringIO()):
            install.setup_local(ROOT, self.root, dry_run=False, no_mcp=True)
        self.assertEqual(state.read_bytes(), saved)


def interrupt_restore(*args):
    raise OSError("simulated shutdown")
