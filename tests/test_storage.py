import importlib
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RUNTIME = Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"
sys.path.insert(0, str(RUNTIME))
storage = importlib.import_module("storage")


class StorageTests(unittest.TestCase):
    def test_rollback_and_lock(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with storage.locked_state(root) as state:
                state["events"].append({"type": "first"})
                with self.assertRaisesRegex(ValueError, "locked"):
                    with storage.locked_state(root):
                        self.fail("Entered already locked state")
            with self.assertRaises(RuntimeError):
                with storage.locked_state(root) as state:
                    state["events"].clear()
                    raise RuntimeError("cancel")
            self.assertEqual(storage.read_state(root)["events"], [{"type": "first"}])
            self.assertFalse((root / ".delivery-kit/state.lock").exists())

    def test_existing_ignore_rules_and_state_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            state_directory = root / ".delivery-kit"
            state_directory.mkdir()
            ignore = state_directory / ".gitignore"
            original = b"# retained\n!old-state.json"
            ignore.write_bytes(original)
            with storage.locked_state(root) as state:
                state["events"].append({"type": "existing"})
            self.assertEqual(ignore.read_bytes(), original + b"\n*\n")
            state_path = state_directory / "state.json"
            previous = state_path.read_bytes()
            with storage.locked_state(root):
                pass
            self.assertEqual(ignore.read_bytes(), original + b"\n*\n")
            self.assertEqual(state_path.read_bytes(), previous)

    @unittest.skipUnless(shutil.which("git"), "Git executable unavailable")
    def test_git_ignores_local_state(self):
        checkout = RUNTIME.parents[2]
        locate = subprocess.run(
            ["git", "-C", str(checkout), "rev-parse", "--absolute-git-dir"],
            capture_output=True, text=True, check=False,
        )
        if locate.returncode:
            self.skipTest("Packaged checkout has no Git metadata to use read-only")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with storage.locked_state(root):
                pass
            result = subprocess.run(
                ["git", f"--git-dir={locate.stdout.strip()}", f"--work-tree={root}",
                 "check-ignore", "--no-index", "--verbose", ".delivery-kit/state.json",
                 ".delivery-kit/knowledge.json"],
                cwd=root, capture_output=True, text=True, check=True,
            )
            lines = result.stdout.splitlines()
            self.assertEqual(len(lines), 2)
            self.assertTrue(all(line.startswith(".delivery-kit/.gitignore:1:*") for line in lines))

    def test_invalid_state_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with storage.locked_state(root):
                pass
            file = root / ".delivery-kit/state.json"
            file.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                storage.read_state(root)

    def test_redirect_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            state_dir = root / ".delivery-kit"
            state_dir.mkdir()
            file = state_dir / "state.json"
            outside = root / "outside.json"
            outside.write_text("unrelated", encoding="utf-8")
            try:
                file.symlink_to(outside)
            except OSError:
                self.skipTest("This OS does not allow creating symlinks")
            with self.assertRaisesRegex(ValueError, "Redirected"):
                storage.read_state(root)
            self.assertEqual(outside.read_text(encoding="utf-8"), "unrelated")
