import contextlib
import io
import os
import stat
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import install


class InstallerTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        root = Path(workspace.name).resolve()
        self.source = root / "kit"
        self.target = root / "project"
        self.target.mkdir()
        for path in install.ALLOWLIST:
            source = self.source / path
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(path.as_posix().encode("utf-8"))
        (self.source / "ignored.txt").write_text("Not in the manifest.", encoding="utf-8")

    def run_install(self, *, dry_run=False):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            install.install(self.source, self.target, dry_run=dry_run)
        return output.getvalue()

    def test_fresh_dry_run_install_and_repeat(self):
        self.assertIn("Would create:", self.run_install(dry_run=True))
        self.assertEqual(list(self.target.iterdir()), [])
        self.assertEqual(self.run_install().count("Created:"), len(install.ALLOWLIST))
        installed = {path.relative_to(self.target) for path in self.target.rglob("*") if path.is_file()}
        self.assertEqual(installed, set(install.ALLOWLIST))
        for path in installed:
            self.assertEqual((self.target / path).read_bytes(), (self.source / path).read_bytes())
        stamps = {path: (self.target / path).stat().st_mtime_ns for path in installed}
        self.assertEqual(self.run_install().count("Already present:"), len(install.ALLOWLIST))
        self.assertEqual(stamps, {path: (self.target / path).stat().st_mtime_ns for path in installed})

    def test_preserves_existing_instructions_and_installs_companion(self):
        existing = self.target / install.INSTRUCTIONS
        existing.write_bytes(b"Project instructions")
        self.assertIn("Preserve AGENTS.md", self.run_install())
        self.assertEqual(existing.read_bytes(), b"Project instructions")
        companion = self.target / install.COMPANION
        self.assertEqual(companion.read_bytes(), (self.source / install.INSTRUCTIONS).read_bytes())
        self.assertEqual(self.run_install().count("Already present:"), len(install.ALLOWLIST))

    def test_aborts_before_writing_when_skill_conflicts(self):
        conflicting_skill = self.target / install.SKILL_FILES[-1]
        conflicting_skill.parent.mkdir(parents=True)
        conflicting_skill.write_bytes(b"Local skill")
        with self.assertRaisesRegex(install.InstallError, "Existing file differs"):
            self.run_install()
        self.assertEqual(conflicting_skill.read_bytes(), b"Local skill")
        self.assertFalse((self.target / install.INSTRUCTIONS).exists())

    def test_aborts_when_companion_conflicts(self):
        (self.target / install.INSTRUCTIONS).write_bytes(b"Project instructions")
        companion = self.target / install.COMPANION
        companion.write_bytes(b"Local companion")
        with self.assertRaisesRegex(install.InstallError, "Existing file differs"):
            self.run_install()
        self.assertEqual(companion.read_bytes(), b"Local companion")
        self.assertFalse((self.target / ".agents").exists())

    def create_link(self, link, destination, *, directory):
        try:
            link.symlink_to(destination, target_is_directory=directory)
        except (NotImplementedError, OSError) as error:
            self.skipTest(f"Symlink creation unavailable: {error}")

    def test_rejects_symlinked_destination_directory(self):
        outside = self.target.parent / "outside"
        outside.mkdir()
        self.create_link(self.target / ".agents", outside, directory=True)
        with self.assertRaisesRegex(install.InstallError, "Link or reparse point"):
            self.run_install()
        self.assertEqual(list(outside.iterdir()), [])
        self.assertFalse((self.target / install.INSTRUCTIONS).exists())

    def test_rejects_dangling_destination_link(self):
        self.create_link(
            self.target / install.INSTRUCTIONS, self.target / "missing.md", directory=False
        )
        with self.assertRaisesRegex(install.InstallError, "Link or reparse point"):
            self.run_install()
        self.assertFalse((self.target / "missing.md").exists())

    def test_rejects_symlinked_source_skill(self):
        source_skill = self.source / install.SKILL_FILES[-1]
        source_skill.unlink()
        self.create_link(source_skill, self.source / install.INSTRUCTIONS, directory=False)
        with self.assertRaisesRegex(install.InstallError, "Link or reparse point"):
            self.run_install()
        self.assertEqual(list(self.target.iterdir()), [])

    def test_rejects_a_hard_link(self):
        outside = self.target.parent / "outside.md"
        outside.write_bytes(b"Outside the project")
        try:
            os.link(outside, self.target / install.INSTRUCTIONS)
        except (NotImplementedError, OSError) as error:
            self.skipTest(f"Hard link creation unavailable: {error}")
        with self.assertRaisesRegex(install.InstallError, "file with one link"):
            self.run_install()
        self.assertEqual(outside.read_bytes(), b"Outside the project")

    def test_rejects_reparse_point_reported_by_lstat(self):
        lstat = Path.lstat

        def inspect(path):
            if path == self.target / ".agents":
                return SimpleNamespace(
                    st_mode=stat.S_IFDIR,
                    st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                )
            return lstat(path)

        with patch.object(Path, "lstat", inspect):
            with self.assertRaisesRegex(install.InstallError, "Link or reparse point"):
                self.run_install()
        self.assertEqual(list(self.target.iterdir()), [])

    def test_requires_explicit_existing_directory(self):
        self.target.rmdir()
        with self.assertRaisesRegex(install.InstallError, "already exist"):
            self.run_install()
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
