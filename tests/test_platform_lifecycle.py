"""Exercise native filesystem behavior without modifying an installed project."""

import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest

import install


RUNTIME = Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime/kit.py"
life = install._trusted_module(RUNTIME, "lifecycle")


class PlatformLifecycleTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "Team café 東京"
        self.root.mkdir()

    def test_config_round_trip_preserves_native_permissions_and_exact_bytes(self):
        relative = Path(".codex/config.toml")
        path = self.root / relative
        path.parent.mkdir()
        original = '# café\r\n'.encode()
        path.write_bytes(original)
        path.chmod(0o600)
        mode = stat.S_IMODE(path.stat().st_mode)
        life.apply(self.root, [(relative, original, original + b"# added\n", 0o644)])
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), mode)
        self.assertEqual(life.run(self.root, ["uninstall"])["paths"], [relative.as_posix()])
        life.run(self.root, ["uninstall", "--apply"])
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), mode)

    def test_hard_link_rejected_before_publication(self):
        original = self.root / "owner.md"
        original.write_bytes(b"owner")
        try:
            os.link(original, self.root / "AGENTS.md")
        except PermissionError:
            if os.environ.get("GITHUB_ACTIONS"):
                raise
            self.skipTest("Local sandbox prohibits creating hard links")
        with self.assertRaises(ValueError):
            life.apply(self.root, [(Path("AGENTS.md"), b"owner", b"changed", 0o644)])
        self.assertEqual(original.read_bytes(), b"owner")
        self.assertFalse((self.root / life.DIRECTORY).exists())
