"""Exercise safe updates against a fresh, synthetic pair of release trees."""

from contextlib import nullcontext, redirect_stderr, redirect_stdout
from io import StringIO
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import update


SKILL = Path(".agents/skills/normal-work/SKILL.md")
ADDITION = Path(".agents/skills/slicehelm-update/SKILL.md")
OPTIMIZATION_FILES = (
    Path(".agents/skills/optimization-coordinator/SKILL.md"),
    Path(".delivery-kit/plugin/skills/optimization-coordinator/SKILL.md"),
)
CLOSE_FILES = (
    Path(".agents/skills/slice-operations/references/close.md"),
    Path(".delivery-kit/plugin/skills/slice-operations/references/close.md"),
)
NEW_FILES = (
    *CLOSE_FILES,
    *OPTIMIZATION_FILES,
    ADDITION,
    Path(".delivery-kit/plugin/skills/slicehelm-update/SKILL.md"),
    Path(".agents/skills/markdown-kanban/SKILL.md"),
    Path(".delivery-kit/plugin/skills/markdown-kanban/SKILL.md"),
    Path(".delivery-kit/runtime/preferences.py"),
)
CONFIG = Path(".codex/config.toml")
STATE = Path(".delivery-kit/state.json")


class UpdateTests(unittest.TestCase):
    def setUp(self):
        fixture = TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        root = Path(fixture.name)
        self.old, self.new, self.target = (root / name for name in ("old", "new", "target"))
        for tree in (self.old, self.new, self.target):
            tree.mkdir()

        old_plugin, new_plugin = update.PLUGIN_ROOTS[1], update.PLUGIN_ROOTS[0]
        for path, original in update._source_files(new_plugin).items():
            if path in NEW_FILES:
                self.write(self.new, original, b"new file")
                continue
            old_original = update._source_files(old_plugin)[path]
            self.write(self.old, old_original, b"unchanged")
            self.write(self.new, original, b"unchanged")
            self.write(self.target, path, b"unchanged")

        self.write(self.old, SKILL, b"old instructions")
        self.write(self.target, SKILL, b"old instructions")
        self.write(self.new, SKILL, b"new instructions")
        self.write(self.target, CONFIG, b"local configuration")
        self.write(self.target, STATE, b"local state")
        self.write(self.old, Path("install.py"), b"raise AssertionError('baseline code was executed')")

    @staticmethod
    def write(root, path, content):
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content)

    def run_update(self, *options):
        output, errors = StringIO(), StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            result = update.main(
                [str(self.target), "--baseline", str(self.old), *options],
                source=self.new,
            )
        return result, output.getvalue() + errors.getvalue()

    def test_preview_apply_and_repeat(self):
        code, text = self.run_update()
        self.assertEqual(code, 0, text)
        self.assertIn(f"update: {SKILL.as_posix()}", text)
        for path in NEW_FILES:
            self.assertIn(f"create: {path.as_posix()}", text)
            self.assertFalse((self.target / path).exists())
        self.assertIn("already-current: AGENTS.md", text)
        self.assertEqual((self.target / SKILL).read_bytes(), b"old instructions")

        code, text = self.run_update("--apply")
        self.assertEqual(code, 0, text)
        self.assertEqual((self.target / SKILL).read_bytes(), b"new instructions")
        for path in NEW_FILES:
            self.assertEqual((self.target / path).read_bytes(), b"new file")
        self.assertEqual((self.target / CONFIG).read_bytes(), b"local configuration")
        self.assertEqual((self.target / STATE).read_bytes(), b"local state")

        code, text = self.run_update("--apply")
        self.assertEqual(code, 0, text)
        self.assertIn(f"already-current: {SKILL.as_posix()}", text)
        for path in NEW_FILES:
            self.assertIn(f"already-current: {path.as_posix()}", text)

    def test_updated_project_matches_fresh_policy_and_preserves_local_state(self):
        import install

        fresh = self.target.parent / "fresh"
        fresh.mkdir()
        with redirect_stdout(StringIO()):
            install.setup_local(update.SOURCE_ROOT, fresh, dry_run=False, no_mcp=True)
        # Use the real current payload against the synthetic prior release.
        with redirect_stdout(StringIO()):
            code = update.main([str(self.target), "--baseline", str(self.old), "--apply"])
        self.assertEqual(code, 0)
        for path in update._source_files(update.PLUGIN_ROOTS[1]):
            with self.subTest(path=path):
                self.assertEqual((fresh / path).read_bytes(), (self.target / path).read_bytes())
        policy = (fresh / "AGENTS.md").read_text(encoding="utf-8")
        for rule in ("complete scoped board", "only changed requirements", "role-specific",
                     "across unrelated commits", "Verify builds only at milestone completion",
                     "Index only changed files", "only verified statuses"):
            self.assertIn(rule, policy)
        self.assertEqual((self.target / CONFIG).read_bytes(), b"local configuration")
        self.assertEqual((self.target / STATE).read_bytes(), b"local state")

    def test_upgrade_from_1_2_1_adds_both_optimization_copies(self):
        baseline = update._source_files(update.PLUGIN_ROOTS[1])
        for path in NEW_FILES:
            if path not in (*OPTIMIZATION_FILES, *CLOSE_FILES):
                self.write(self.old, baseline[path], b"new file")
                self.write(self.target, path, b"new file")
        code, text = self.run_update("--apply")
        self.assertEqual(code, 0, text)
        for path in OPTIMIZATION_FILES:
            self.assertIn(f"create: {path.as_posix()}", text)
            self.assertEqual((self.target / path).read_bytes(), b"new file")

    def test_partial_close_baseline_fails_before_writing(self):
        baseline = update._source_files(update.PLUGIN_ROOTS[1])
        for path in CLOSE_FILES:
            with self.subTest(path=path):
                self.write(self.old, baseline[path], b"old reference")
                code, text = self.run_update("--apply")
                self.assertEqual(code, 1, text)
                self.assertEqual((self.target / SKILL).read_bytes(), b"old instructions")
                self.assertFalse(any((self.target / item).exists() for item in CLOSE_FILES))
                (self.old / baseline[path]).unlink()

    def test_linked_close_missing_from_baseline_fails_before_writing(self):
        baseline = update._source_files(update.PLUGIN_ROOTS[1])
        for path in CLOSE_FILES:
            with self.subTest(path=path):
                skill = path.parents[1] / "SKILL.md"
                self.write(self.old, baseline[skill], b"[closure rules](references/close.md)")
                code, text = self.run_update("--apply")
                self.assertEqual(code, 1, text)
                self.assertIn("references/close.md", text)
                self.assertEqual((self.target / SKILL).read_bytes(), b"old instructions")
                self.write(self.old, baseline[skill], b"unchanged")

    def test_local_edit_or_occupied_addition_fails_preflight(self):
        for path in (SKILL, ADDITION, *OPTIMIZATION_FILES, *CLOSE_FILES):
            with self.subTest(path=path):
                self.write(self.target, path, b"local edit")
                code, text = self.run_update("--apply")
                self.assertEqual(code, 1, text)
                self.assertIn(f"conflict: {path.as_posix()}", text)
                self.assertEqual((self.target / path).read_bytes(), b"local edit")
                other = ADDITION if path == SKILL else SKILL
                if other == ADDITION:
                    self.assertFalse((self.target / other).exists())
                    self.write(self.target, SKILL, b"old instructions")
                else:
                    self.assertEqual((self.target / other).read_bytes(), b"old instructions")
                    (self.target / path).unlink()

    def test_companion_is_updated_and_primary_kept(self):
        self.write(self.new, update.INSTRUCTIONS, b"new upstream")
        self.write(self.target, update.INSTRUCTIONS, b"project rules")
        self.write(self.target, update.COMPANION, b"unchanged")
        code, text = self.run_update("--apply")
        self.assertEqual(code, 0, text)
        self.assertIn(f"update: {update.COMPANION.as_posix()}", text)
        self.assertEqual((self.target / update.INSTRUCTIONS).read_bytes(), b"project rules")
        self.assertEqual((self.target / update.COMPANION).read_bytes(), b"new upstream")

        self.write(self.target, update.COMPANION, b"locally edited companion")
        code, text = self.run_update("--apply")
        self.assertEqual(code, 1, text)
        self.assertIn(f"conflict: {update.COMPANION.as_posix()}", text)
        self.assertEqual((self.target / update.COMPANION).read_bytes(), b"locally edited companion")

    def test_unsafe_path_is_rejected(self):
        with patch.object(update, "_source_files", return_value={Path("../escape"): SKILL}):
            code, text = self.run_update("--apply")
        self.assertEqual(code, 1, text)
        self.assertIn("Unsafe managed path", text)
        self.assertEqual((self.target / SKILL).read_bytes(), b"old instructions")

    def test_target_hardlink_is_rejected(self):
        link = self.target / SKILL
        link.unlink()
        reported_hardlink = nullcontext()
        try:
            os.link(self.old / SKILL, link)
        except PermissionError:
            # Restricted Windows runs cannot create a hard link. Exercise the same
            # guard through the OS metadata it consumes.
            self.write(self.target, SKILL, b"old instructions")
            real_lstat = Path.lstat

            def lstat(path):
                info = real_lstat(path)
                if path == link:
                    return SimpleNamespace(st_mode=info.st_mode, st_nlink=2)
                return info

            reported_hardlink = patch.object(Path, "lstat", lstat)
        with reported_hardlink:
            code, text = self.run_update("--apply")
        self.assertEqual(code, 1, text)
        self.assertIn("one link", text)
        self.assertEqual(link.read_bytes(), b"old instructions")

    def test_source_parent_symlink_is_rejected(self):
        link = self.new / ".agents/skills/linked"
        try:
            link.symlink_to(self.new / SKILL.parent, target_is_directory=True)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            # Junctions exercise the same reparse-point guard without requiring Developer Mode.
            fixture_env = os.environ | {
                "SLICEHELM_TEST_JUNCTION": str(link),
                "SLICEHELM_TEST_JUNCTION_TARGET": str(self.new / SKILL.parent),
            }
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 "New-Item -ErrorAction Stop -ItemType Junction -Path $env:SLICEHELM_TEST_JUNCTION "
                 "-Target $env:SLICEHELM_TEST_JUNCTION_TARGET | Out-Null"],
                env=fixture_env, capture_output=True, check=False,
            )
            if result.returncode:
                self.skipTest("environment disallows both directory symlinks and junctions")
        with patch.object(update, "_source_files", return_value={SKILL: link.relative_to(self.new) / "SKILL.md"}):
            code, text = self.run_update("--apply")
        self.assertEqual(code, 1, text)
        self.assertIn("Link or reparse point", text)

    def test_failed_publication_rolls_back_updates_and_creates(self):
        replace = os.replace
        self.write(self.new, update.INSTRUCTIONS, b"new upstream")

        def fail_on_last_update(source, destination):
            if destination == self.target / update.INSTRUCTIONS:
                raise OSError("simulated publication failure")
            return replace(source, destination)

        with patch.object(update.os, "replace", side_effect=fail_on_last_update):
            code, text = self.run_update("--apply")
        self.assertEqual(code, 1, text)
        self.assertIn("simulated publication failure", text)
        self.assertEqual((self.target / update.INSTRUCTIONS).read_bytes(), b"unchanged")
        self.assertEqual((self.target / SKILL).read_bytes(), b"old instructions")
        self.assertFalse((self.target / ADDITION.parent).exists())
        self.assertFalse(list(self.target.rglob(".slicehelm-update-*")))


if __name__ == "__main__":
    unittest.main()
