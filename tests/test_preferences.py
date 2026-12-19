import json
import os
import runpy
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "plugins/software-delivery-kit/runtime/preferences.py"
)
DEFAULTS = {
    "tracker": "markdown",
    "github": "off",
    "dashboard": "off",
    "mcp": "on",
    "graphrag": "defer",
    "qa_merge": "off",
}


class PreferencesTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name).resolve()
        self.root = self.base / "project with spaces"
        self.directory = self.root / ".delivery-kit"
        self.directory.mkdir(parents=True)
        self.preferences = self.directory / "preferences.json"
        self.cards = self.root / "TEAMSTAQ-CARDS.md"

    def invoke(self, *args, root=None):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--root", str(root or self.root), *args],
            text=True, encoding="utf-8", capture_output=True, check=False,
        )

    def save(self, *args, root=None, **overrides):
        options = {**DEFAULTS, **overrides}
        if "qa_merge" not in overrides:
            options.pop("qa_merge")
        flags = [item for key, value in options.items() for item in ("--" + key.replace("_", "-"), value)]
        return self.invoke(*flags, *args, root=root)

    def assert_success(self, process, expected):
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual(json.loads(process.stdout), expected)

    def test_explicit_choices_required(self):
        self.assertEqual(self.invoke().returncode, 2)
        self.assertEqual(self.invoke("--tracker", "markdown").returncode, 2)
        self.assertEqual(self.save(tracker="offline").returncode, 2)
        self.assertEqual(self.invoke("--show", "--tracker", "markdown").returncode, 2)
        self.assertEqual(self.invoke("--show").returncode, 1)
        self.assertFalse(self.preferences.exists())
        self.assertFalse(self.cards.exists())

    def test_onboarding_show_and_idempotency(self):
        state = self.directory / "state.json"
        state.write_bytes(b"original state\r\n")
        config = self.root / ".mcp.json"
        config.write_bytes(b"original config\r\n")
        self.assert_success(self.save(), DEFAULTS)
        cards = self.cards.read_text(encoding="utf-8")
        self.assertIn("## [SLICE-ID]", cards)
        self.assertIn("### [SLICE-ID.1]", cards)
        self.assertIn("Parent: [SLICE-ID]", cards)
        self.assertIn("Given [starting state]", cards)
        self.assertIn("in_progress", cards)
        original_times = [path.stat().st_mtime_ns for path in (self.preferences, self.cards)]
        self.assert_success(self.invoke("--show"), DEFAULTS)
        self.assert_success(self.save(), DEFAULTS)
        self.assertEqual(json.loads(self.preferences.read_text(encoding="utf-8")), DEFAULTS)
        self.assertEqual(
            [path.stat().st_mtime_ns for path in (self.preferences, self.cards)], original_times
        )
        self.assertEqual(state.read_bytes(), b"original state\r\n")
        self.assertEqual(config.read_bytes(), b"original config\r\n")
        self.assertCountEqual(list(self.directory.iterdir()), [state, self.preferences])

    def test_reconfigure_preserves_preexisting_cards_and_supports_other_choices(self):
        original = b"# My existing cards\r\n"
        self.cards.write_bytes(original)
        self.assert_success(self.save(), DEFAULTS)
        changed = dict(tracker="linear", github="on", dashboard="on", mcp="off", graphrag="local", qa_merge="off")
        refused = self.save(**changed)
        self.assertEqual(refused.returncode, 1)
        self.assertIn("--reconfigure", refused.stderr)
        self.assert_success(self.invoke("--show"), DEFAULTS)
        self.assert_success(self.save("--reconfigure", **changed), changed)
        self.assertEqual(self.cards.read_bytes(), original)
        self.assert_success(
            self.save("--reconfigure", graphrag="existing"),
            {**DEFAULTS, "graphrag": "existing"},
        )
        self.assertEqual(self.cards.read_bytes(), original)

    def test_legacy_preferences_default_to_off_without_rewriting(self):
        legacy = {**DEFAULTS, "github": "on"}
        legacy.pop("qa_merge")
        raw = json.dumps(legacy).encode()
        self.preferences.write_bytes(raw)
        self.assert_success(self.invoke("--show"), {**legacy, "qa_merge": "off"})
        self.assertEqual(self.preferences.read_bytes(), raw)

    def test_qa_merge_requires_explicit_opt_in_and_github(self):
        self.assertEqual(self.save(qa_merge="on").returncode, 1)
        self.assertFalse(self.preferences.exists())
        self.assertFalse(self.cards.exists())
        github = {**DEFAULTS, "github": "on"}
        self.assert_success(self.save(github="on"), github)
        enabled = {**github, "qa_merge": "on"}
        self.assert_success(self.save("--reconfigure", github="on", qa_merge="on"), enabled)
        self.assert_success(self.save("--reconfigure", github="on", mcp="off"), {**enabled, "mcp": "off"})
        self.assert_success(self.save("--reconfigure"), DEFAULTS)
        self.preferences.write_text(json.dumps({**DEFAULTS, "qa_merge": "on"}), encoding="utf-8")
        self.assertEqual(self.invoke("--show").returncode, 1)

    def test_modes_and_legacy_feature_defaults(self):
        runtime = runpy.run_path(str(SCRIPT))
        enabled = runtime["enabled_features"]
        all_features = frozenset(runtime["FEATURES"])
        self.assertEqual(enabled(self.base), all_features)
        self.assertEqual(enabled(self.root), all_features)
        orchestrator = {**DEFAULTS, "mode": "orchestrator"}
        self.assert_success(self.save(mode="orchestrator"), orchestrator)
        self.assert_success(self.invoke("--show"), orchestrator)
        self.assertEqual(enabled(self.root), {"orchestration", "smoke", "knowledge", "context"})
        self.assertFalse(self.cards.exists())
        self.assertEqual(self.save(mode="full-studio").returncode, 1)
        self.assert_success(self.save("--reconfigure", mode="full-studio"), {**DEFAULTS, "mode": "full-studio"})
        self.assertTrue(self.cards.exists())
        self.assertEqual(enabled(self.root), all_features)
        self.preferences.write_text(json.dumps(DEFAULTS), encoding="utf-8")
        self.assertEqual(enabled(self.root), all_features)

    def test_custom_features_and_reconfiguration(self):
        enabled = runpy.run_path(str(SCRIPT))["enabled_features"]
        custom = {**DEFAULTS, "mode": "custom", "features": []}
        self.assert_success(self.save(mode="custom", features="none"), custom)
        self.assertEqual(enabled(self.root), frozenset())
        self.assert_success(self.save("--reconfigure", mcp="off"), {**custom, "mcp": "off"})
        self.assertFalse(self.cards.exists())
        chosen = {**custom, "features": ["kanban", "context"]}
        self.assert_success(self.save("--reconfigure", mode="custom", features="context,kanban"), chosen)
        self.assertEqual(enabled(self.root), {"kanban", "context"})
        self.assertTrue(self.cards.exists())

    def test_invalid_mode_inputs_and_stored_preferences(self):
        enabled = runpy.run_path(str(SCRIPT))["enabled_features"]
        for options in ({"mode": "invalid"}, {"features": "smoke"}, {"mode": "custom"},
                        {"mode": "full-studio", "features": "none"},
                        {"mode": "custom", "features": "qa,qa"},
                        {"mode": "custom", "features": "unknown"}):
            self.assertEqual(self.save(**options).returncode, 2)
        self.assertEqual(self.invoke("--show", "--mode", "orchestrator").returncode, 2)
        self.assertFalse(self.preferences.exists())
        for invalid in ({"mode": []}, {"features": []}, {"mode": "custom"},
                        {"mode": "custom", "features": "qa"},
                        {"mode": "custom", "features": [[]]},
                        {"mode": "custom", "features": ["qa", "qa"]},
                        {"mode": "orchestrator", "github": "on", "qa_merge": "on"}):
            self.preferences.write_text(json.dumps({**DEFAULTS, **invalid}), encoding="utf-8")
            with self.assertRaises(ValueError):
                enabled(self.root)

    def test_qa_merge_requires_both_features(self):
        for feature in ("qa", "release"):
            rejected = self.save(mode="custom", features=feature, github="on", qa_merge="on")
            self.assertEqual(rejected.returncode, 1)
        allowed = {**DEFAULTS, "github": "on", "qa_merge": "on", "mode": "custom"}
        self.assert_success(self.save(features="qa,release", **allowed), {**allowed, "features": ["qa", "release"]})
        self.assert_success(self.save("--reconfigure", mode="orchestrator", github="on"),
                            {**DEFAULTS, "mode": "orchestrator", "github": "on"})
        self.assertFalse(self.cards.exists())

    def test_linear_does_not_create_cards(self):
        chosen = {**DEFAULTS, "tracker": "linear"}
        self.assert_success(self.save(tracker="linear"), chosen)
        self.assertFalse(self.cards.exists())
        self.assert_success(self.save("--reconfigure"), DEFAULTS)
        self.assertTrue(self.cards.is_file())

    def test_rejects_traversal_and_missing_setup(self):
        traversed = self.root / ".." / self.root.name
        self.assertEqual(self.save(root=traversed).returncode, 1)
        self.directory.rmdir()
        self.assertEqual(self.save().returncode, 1)
        self.assertFalse(self.directory.exists())

    def test_rejects_invalid_preferences_and_busy_lock(self):
        self.preferences.write_bytes(b'{"unexpected": "value"}')
        self.assertEqual(self.save("--reconfigure").returncode, 1)
        self.assertEqual(self.preferences.read_bytes(), b'{"unexpected": "value"}')
        self.preferences.unlink()
        (self.directory / "preferences.lock").mkdir()
        blocked = self.save()
        self.assertEqual(blocked.returncode, 1)
        self.assertIn("locked", blocked.stderr)
        self.assertFalse(self.cards.exists())

    def test_rejects_hardlinked_preferences_and_cards(self):
        outside = self.base / "outside.txt"
        outside.write_bytes(b"outside")
        try:
            os.link(outside, self.preferences)
        except OSError as exc:
            self.skipTest(f"Hardlinks are unavailable: {exc}")
        self.assertEqual(self.invoke("--show").returncode, 1)
        self.assertEqual(self.save("--reconfigure").returncode, 1)
        self.preferences.unlink()
        os.link(outside, self.cards)
        self.assertEqual(self.save().returncode, 1)
        self.assertFalse(self.preferences.exists())
        self.assertEqual(outside.read_bytes(), b"outside")

    def test_rejects_link_metadata_without_filesystem_privileges(self):
        checked_path = runpy.run_path(str(SCRIPT))["checked_path"]
        cases = [
            (stat.S_IFLNK, 0, 1, False),
            (stat.S_IFDIR, stat.FILE_ATTRIBUTE_REPARSE_POINT, 1, True),
            (stat.S_IFREG, 0, 2, False),
        ]
        for mode, attributes, links, directory in cases:
            with self.subTest(mode=mode, attributes=attributes, links=links):
                path = Mock()
                path.lstat.return_value = SimpleNamespace(
                    st_mode=mode, st_file_attributes=attributes, st_nlink=links
                )
                with self.assertRaises(ValueError):
                    checked_path(path, directory=directory)

    def test_rejects_symlinked_root_containing_project(self):
        alias = self.base / "alias"
        try:
            alias.symlink_to(self.base, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"Symlinks are unavailable: {exc}")
        self.assertEqual(self.save(root=alias / self.root.name).returncode, 1)
        self.assertFalse(self.preferences.exists())

    def test_rejects_symlinked_state_directory(self):
        sentinel = self.base / "other"
        sentinel.mkdir()
        self.directory.rmdir()
        try:
            self.directory.symlink_to(sentinel, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"Symlinks are unavailable: {exc}")
        self.assertEqual(self.save().returncode, 1)
        self.assertEqual(list(sentinel.iterdir()), [])

    @unittest.skipUnless(os.name == "nt", "Junctions are specific to Windows")
    def test_rejects_junctions_in_project_path(self):
        import _winapi

        alias = self.base / "junction"
        try:
            _winapi.CreateJunction(str(self.base), str(alias))
        except OSError as exc:
            self.skipTest(f"Junctions are unavailable: {exc}")
        self.addCleanup(alias.rmdir)
        self.assertEqual(self.save(root=alias / self.root.name).returncode, 1)
        self.assertFalse(self.preferences.exists())


if __name__ == "__main__":
    unittest.main()
