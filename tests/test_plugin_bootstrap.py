"""Verify TeamStaq packaging and project-local installation."""

from contextlib import redirect_stdout
import hashlib
from io import BytesIO, StringIO
import json
import os
import stat
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

import install
from scripts.package_plugin import sync_package


ROOT = Path(__file__).resolve().parents[1]
REVISION = "a" * 40
CLOSE = Path("skills/slice-operations/references/close.md")


def make_archive(*, extra=None, omit_recent=False, omit_preferences=False, omit_close=(), legacy=False):
    contents = BytesIO()
    prefix = f"TeamStaq-{REVISION}/"
    plugin = ROOT / "plugins" / "software-delivery-kit"
    if not plugin.exists():
        plugin = ROOT / "plugins" / "teamstaq"
    with ZipFile(contents, "w") as archive:
        def add_file(path, base, side):
            relative = path.relative_to(base)
            name = prefix + path.relative_to(ROOT).as_posix()
            if relative == CLOSE and (legacy or side in omit_close):
                return
            if omit_preferences and relative == Path("runtime/preferences.py"):
                return
            if omit_recent and relative == Path("runtime/kit.py"):
                # Pre-profile bootstraps only need init and doctor. A modern kit
                # with its required preferences module removed is a broken package.
                archive.writestr(name, """import json, sys
from pathlib import Path
from storage import locked_state, initialized
root = Path(sys.argv[2])
if sys.argv[3] == 'init':
    with locked_state(root):
        pass
elif sys.argv[3] == 'doctor':
    print(json.dumps(dict(initialized=initialized(root))))
else:
    raise ValueError(sys.argv)
""")
                return
            if legacy and relative == Path("skills/slice-operations/SKILL.md"):
                archive.writestr(name, "# Slice operations before selective loading")
            else:
                archive.write(path, name)

        for path in (*install.ALLOWLIST, *install.TEMPLATE_FILES):
            if omit_recent and set(install.NEW_SKILLS).intersection(path.parts):
                continue
            add_file(ROOT / path, ROOT / ".agents" if path.parts[0] == ".agents" else ROOT, "project")
        for path in plugin.rglob("*"):
            if omit_recent and {*install.NEW_SKILLS, "preferences.py"}.intersection(
                path.relative_to(plugin).parts
            ):
                continue
            if path.is_file() and "__pycache__" not in path.parts:
                add_file(path, plugin, "plugin")
        if extra:
            archive.writestr(prefix + extra, "unsafe")
    return contents.getvalue()


def run_bootstrap(target, payload, *, dry_run=False, checksum=None):
    with patch.object(install, "urlopen", return_value=BytesIO(payload)):
        install.bootstrap(
            target, commit=REVISION, checksum=checksum or hashlib.sha256(payload).hexdigest(),
            dry_run=dry_run,
        )


class BootstrapTests(unittest.TestCase):
    def test_legacy_release_without_close_references(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            target = Path(directory).resolve()
            run_bootstrap(target, make_archive(legacy=True))
            for base in (target / ".agents", target / install.PROJECT_KIT / "plugin"):
                self.assertTrue((base / "skills/slice-operations/SKILL.md").is_file())
                self.assertFalse((base / CLOSE).exists())

    def test_missing_required_close_references_fail_before_writing(self):
        for omitted in (("project",), ("plugin",), ("project", "plugin")):
            with self.subTest(omitted=omitted), tempfile.TemporaryDirectory() as directory:
                target = Path(directory).resolve()
                with self.assertRaises(install.InstallError):
                    run_bootstrap(target, make_archive(omit_close=omitted))
                self.assertEqual(list(target.iterdir()), [])

    def test_mode_runtime_missing_preferences_is_rejected_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory).resolve()
            with self.assertRaisesRegex(install.InstallError, "requires preferences.py"):
                run_bootstrap(target, make_archive(omit_preferences=True))
            self.assertEqual(list(target.iterdir()), [])

    def test_archive_before_new_skills_and_preferences_remains_installable(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory).resolve()
            with redirect_stdout(StringIO()):
                run_bootstrap(target, make_archive(omit_recent=True))
            self.assertTrue((target / install.PROJECT_KIT / "state.json").is_file())
            self.assertFalse((target / install.PREFERENCES_SCRIPT).exists())
            for name in install.NEW_SKILLS:
                self.assertFalse((target / f".agents/skills/{name}/SKILL.md").exists())
                self.assertFalse((target / install.PROJECT_KIT / f"plugin/skills/{name}/SKILL.md").exists())

    def test_archive_with_only_one_new_skill_copy_is_rejected(self):
        for name in install.NEW_SKILLS:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                payload = make_archive(omit_recent=True, extra=f".agents/skills/{name}/SKILL.md")
                target = Path(directory).resolve()
                with self.assertRaises(KeyError):
                    run_bootstrap(target, payload)
                self.assertEqual(list(target.iterdir()), [])

    def test_preview_real_install_project_mcp_and_repeat(self):
        payload = make_archive()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory).resolve()
            config = target / install.PROJECT_CONFIG
            config.parent.mkdir()
            existing_config = b'[mcp_servers.other]\ncommand = "example"\n'
            config.write_bytes(existing_config)
            marketplace = target / install.PROJECT_MARKETPLACE
            marketplace.parent.mkdir(parents=True)
            marketplace.write_text('{"name":"my-market","plugins":[]}', encoding="utf-8")
            notes = target / "AGENTS.md"
            notes.write_text("Project instructions", encoding="utf-8")

            with redirect_stdout(StringIO()):
                run_bootstrap(target, payload, dry_run=True)
                self.assertEqual(config.read_bytes(), existing_config)
                self.assertFalse((target / install.PROJECT_KIT).exists())
                run_bootstrap(target, payload)
                first_config = config.read_bytes()
                first_marketplace = marketplace.read_bytes()
                run_bootstrap(target, payload)

            self.assertTrue(first_config.startswith(existing_config))
            self.assertEqual(config.read_bytes(), first_config)
            self.assertEqual(marketplace.read_bytes(), first_marketplace)
            self.assertEqual(notes.read_text(encoding="utf-8"), "Project instructions")
            self.assertEqual(json.loads(first_marketplace)["name"], "my-market")
            self.assertTrue((target / install.PROJECT_KIT / "state.json").is_file())
            self.assertTrue((target / install.PREFERENCES_SCRIPT).is_file())
            for base in (target / ".agents", target / install.PROJECT_KIT / "plugin"):
                self.assertEqual((base / CLOSE).read_bytes(), (ROOT / ".agents" / CLOSE).read_bytes())
            for name in install.NEW_SKILLS:
                self.assertTrue((target / f".agents/skills/{name}/SKILL.md").is_file())
                self.assertTrue((target / install.PROJECT_KIT / f"plugin/skills/{name}/SKILL.md").is_file())
            runtime = target / install.PROJECT_KIT / "runtime/kit.py"
            expected_args = install._runtime_args(runtime, target, "mcp")
            self.assertEqual(expected_args[:3], ["-I", "-B", "-c"])
            self.assertEqual(expected_args[-4:], [str(runtime), "--root", str(target), "mcp"])
            config_text = config.read_text(encoding="utf-8")
            self.assertIn(f"args = {json.dumps(expected_args, ensure_ascii=False)}", config_text)
            ping = subprocess.run(
                [sys.executable, *expected_args],
                input='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}\n',
                text=True, capture_output=True, check=True, timeout=10,
            )
            self.assertIn("serverInfo", json.loads(ping.stdout)["result"])

    def test_tampered_archive_or_unsafe_path_cannot_write(self):
        payload = make_archive(extra="../outside.md")
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory).resolve()
            with self.assertRaisesRegex(install.InstallError, "checksum"):
                run_bootstrap(target, payload, checksum="0" * 64)
            with self.assertRaisesRegex(install.InstallError, "Unexpected path"):
                run_bootstrap(target, payload)
            self.assertEqual(list(target.iterdir()), [])

    def test_existing_conflicting_server_prevents_runtime_install(self):
        payload = make_archive()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory).resolve()
            config = target / install.PROJECT_CONFIG
            config.parent.mkdir()
            existing = b'[mcp_servers.teamstaq]\ncommand = "other"\n'
            config.write_bytes(existing)
            with self.assertRaises(install.InstallError):
                run_bootstrap(target, payload)
            self.assertEqual(config.read_bytes(), existing)
            self.assertFalse((target / install.PROJECT_KIT).exists())


class LocalSetupTests(unittest.TestCase):
    def test_local_cli_and_source_runtime_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory).resolve()
            poison = target / "storage.py"
            poison.write_text("raise RuntimeError('Target import was executed')", encoding="utf-8")
            command = [sys.executable, "-I", "-B", str(ROOT / "install.py"), str(target), "--setup"]
            environment = {**os.environ, "PYTHONPATH": str(target)}
            subprocess.run(
                [*command, "--dry-run"], cwd=target, env=environment, check=True,
                capture_output=True, timeout=45,
            )
            self.assertEqual(list(target.iterdir()), [poison])

            with patch.dict(os.environ, {"PYTHONPATH": str(target)}):
                with patch.object(install.subprocess, "run", wraps=subprocess.run) as child:
                    with patch.object(install, "urlopen", side_effect=AssertionError("Unexpected network")):
                        self.assertEqual(install.main([str(target), "--setup"]), 0)
            calls = [call.args[0] for call in child.call_args_list]
            self.assertEqual([call[-1] for call in calls], ["init", "doctor"])
            marketplace = json.loads((ROOT / ".agents/plugins/marketplace.json").read_bytes())
            source_plugin = ROOT / marketplace["plugins"][0]["source"]["path"]
            for call in calls:
                self.assertEqual(call[1:4], ["-I", "-B", "-c"])
                self.assertEqual(Path(call[-4]), source_plugin / "runtime" / "kit.py")
                self.assertEqual(call[-3:-1], ["--root", str(target)])

            state_path = target / install.PROJECT_KIT / "state.json"
            initial_state = json.loads(state_path.read_bytes())
            config = target / install.PROJECT_CONFIG
            config_bytes = config.read_bytes()
            subprocess.run(command, cwd=target, env=environment, check=True, capture_output=True, timeout=45)
            self.assertEqual(config.read_bytes(), config_bytes)
            self.assertEqual(json.loads(state_path.read_bytes()), initial_state)

    def test_local_runtime_conflict_and_reparse_block_setup(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory).resolve()
            runtime = target / install.PROJECT_KIT / "runtime"
            runtime.mkdir(parents=True)
            existing = runtime / "kit.py"
            existing.write_text("Existing project file", encoding="utf-8")
            with self.assertRaisesRegex(install.InstallError, "Existing file differs"):
                install.setup_local(ROOT, target, dry_run=False)
            self.assertFalse((target / "AGENTS.md").exists())
            self.assertEqual(existing.read_text(encoding="utf-8"), "Existing project file")
            real_lstat = Path.lstat

            def lstat(path):
                if path == runtime:
                    return SimpleNamespace(
                        st_mode=stat.S_IFDIR, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                    )
                return real_lstat(path)

            with patch.object(Path, "lstat", lstat):
                with self.assertRaisesRegex(install.InstallError, "Link or reparse point"):
                    install.setup_local(ROOT, target, dry_run=False)
            with self.assertRaisesRegex(install.InstallError, "parent traversal"):
                install.setup_local(ROOT, target / "..", dry_run=False)
            self.assertFalse((target / install.PROJECT_CONFIG).exists())


class PluginTests(unittest.TestCase):
    def test_marketplace_entry_and_packaged_assets(self):
        marketplace = json.loads((ROOT / ".agents/plugins/marketplace.json").read_bytes())
        self.assertEqual(marketplace["name"], "teamstaq-marketplace")
        self.assertEqual(len(marketplace["plugins"]), 1)
        entry = marketplace["plugins"][0]
        plugin = ROOT / entry["source"]["path"]
        manifest = json.loads((plugin / ".codex-plugin/plugin.json").read_bytes())
        self.assertEqual(manifest["name"], "teamstaq")
        self.assertEqual(manifest["name"], entry["name"])
        self.assertNotIn("mcpServers", manifest)
        self.assertFalse((plugin / ".mcp.json").exists())
        self.assertTrue((plugin / manifest["skills"] / "delivery-kit-setup/SKILL.md").is_file())
        for name in install.NEW_SKILLS:
            self.assertTrue((plugin / manifest["skills"] / name / "SKILL.md").is_file())
        self.assertEqual(sync_package(ROOT, check=True), [])


if __name__ == "__main__":
    unittest.main()
