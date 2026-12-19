"""Exercise real installed entry points without a user project or external services."""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import install
from scripts import update

ROOT = Path(__file__).resolve().parents[1]


class ProjectContextTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "user project"
        self.root.mkdir()
        self.runtime = self.root / ".delivery-kit/runtime/kit.py"
        self.override = b"# Owner rules\nNever publish a preview.\n"
        (self.root / "AGENTS.md").write_bytes(self.override)
        with redirect_stdout(io.StringIO()):
            install.setup_local(ROOT, self.root, dry_run=False, no_mcp=True, demo=True)

    def cli(self, *args, stdin=None, success=True):
        result = subprocess.run([sys.executable, "-B", str(self.runtime), "--root", str(self.root), *args],
                                capture_output=True, text=True, input=stdin, timeout=25)
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        if not success:
            return result.stderr
        return json.loads(result.stdout) if stdin is None else [
            json.loads(line)["result"] for line in result.stdout.splitlines()
        ]

    def test_installed_rules_and_procedures_match_catalog(self):
        from scripts.package_plugin import audit
        self.assertEqual(list(audit(ROOT)), [])
        self.assertEqual((self.root / install.COMPANION).read_bytes(), (ROOT / "AGENTS.md").read_bytes())
        for path in install.SKILL_FILES:
            data = (self.root / path).read_bytes().replace(b"\r\n", b"\n")
            mirror = self.root / ".delivery-kit/plugin" / Path(*path.parts[1:])
            self.assertEqual(data, mirror.read_bytes().replace(b"\r\n", b"\n"))
        for text in ("QA sends Main and DevOps", "Reserve UAT for the assembled slice",
                     "Even an unrelated commit requires a fresh check", "UAT and build checks card-scoped"):
            for path in (*install.ALLOWLIST, *install.TEMPLATE_FILES):
                self.assertNotIn(text, (ROOT / path).read_text(encoding="utf8"), path)
        board = self.root / "TEAMSTAQ-CARDS.md"
        subprocess.run([sys.executable, "-B", str(self.runtime.with_name("preferences.py")),
                        "--root", str(self.root), "--tracker", "markdown", "--github", "off",
                        "--dashboard", "off", "--mcp", "off", "--graphrag", "defer", "--qa-merge", "off"],
                       check=True, capture_output=True)
        self.assertEqual(board.read_text(encoding="utf8").count("Milestone: [Milestone ID]"), 2)

    def test_instruction_precedence_recovery_and_gates(self):
        override = self.root / "AGENTS.override.md"
        owner = self.root / "AGENTS.md"
        owner.write_bytes(self.override + b"TeamStaq report language = English\n")
        override.write_bytes(b"TeamStaq report language = French\nKeep game decisions.\n")
        self.cli("context", "sync")
        audit = self.cli("instructions", "reconcile", "--apply")
        self.assertEqual(len(audit["omitted"]), 1)
        args = ["context", "get-context", "--role", "developer", "--task", "design"]
        first = self.cli(*args)
        self.assertIn("French", str(first["passages"]))
        self.assertIn("Never publish a preview", str(first["passages"]))
        self.assertNotIn("language = English", str(first["passages"]))
        override.write_bytes(b"TeamStaq report language = German\n")
        changed = self.cli(*args, "--retained", first["kernelReceipt"])
        self.assertNotIn("kernelReused", changed)
        self.assertIn("German", str(changed["passages"]))
        self.cli("instructions", "restore", "--snapshot", audit["snapshot"], "--apply")
        self.assertIn("French", override.read_text())
        self.cli("instructions", "verify", "--snapshot", audit["snapshot"])
        override.write_text("qa_merge=on\nqa_merge=off\n")
        self.assertTrue(self.cli("instructions", "audit")["review"])
        self.assertIn("Conflicting", self.cli(*args, success=False))

    def test_retained_kernel_is_scoped_and_cache_stays_complete(self):
        args = ["context", "get-context", "--task", "Check export", "--operation", "inspect",
                "--scope", "EXPORT-01", "--role", "qa"]
        first = self.cli(*args)
        ack = ["--retained", first["kernelReceipt"]]
        reuse = self.cli(*args, *ack)
        self.assertTrue(reuse["kernelReused"])
        self.assertEqual(first["mandatoryIds"], reuse["mandatoryIds"])
        self.assertEqual([p for p in first["passages"] if p["path"] not in
                          ("AGENTS.md", "AGENTS.software-delivery-kit.md")], reuse["passages"])
        self.assertEqual(first["passages"], self.cli(*args)["passages"])
        self.assertNotIn("kernelReused", self.cli(*args[:-1], "developer", *ack))
        self.assertNotIn("kernelReused", self.cli(*args[:-4], "--role", "qa", *ack))
        self.cli("coordination", "checkpoint", "EXPORT-01", "--scope", "orders", "--next", "wait",
                 "--hold", "stop")
        self.assertEqual(self.cli(*args, *ack)["live"]["checkpoint"]["holds"], ["stop"])
        with (self.root / "AGENTS.md").open("a", encoding="utf8") as stream:
            stream.write("\nNew mandatory constraint.\n")
        self.cli("context", "sync")
        changed = self.cli(*args, *ack)
        self.assertNotEqual(first["kernelReceipt"], changed["kernelReceipt"])
        self.assertIn("New mandatory constraint", str(changed["passages"]))

    def test_real_mcp_routes_and_cache(self):
        self.cli("metrics", "enable")
        health = self.cli("context", "get-index-health")
        self.assertEqual(health["status"], "ready")
        self.assertEqual(health["documents"], len(install.SKILLS) + 3)
        body = {"task": "Check export", "role": "qa", "operation": "ready_for_review",
                "budget": 1, "scope": "EXPORT-01"}
        args = ["context", "get-context"]
        for key, value in body.items():
            args.extend(["--" + key, str(value)])
        first = self.cli(*args)
        self.assertFalse(first["cacheHit"])
        self.assertTrue(first["overBudget"])
        self.assertTrue({"verification-evidence", "department-delegation", "AGENTS.md",
                         "AGENTS.software-delivery-kit.md"} <= set(first["mandatoryIds"]))
        self.assertTrue(self.cli(*args)["cacheHit"])
        self.assertEqual(len(self.cli("context", "metrics")), 2)
        self.cli("coordination", "checkpoint", "EXPORT-01", "--scope", "orders", "--next", "await approval",
                 "--hold", "stop")
        held = self.cli(*args)
        self.assertFalse(held["cacheHit"])
        self.assertEqual(held["live"]["checkpoint"]["holds"], ["stop"])
        requests = [
            ("get_context", body), ("get_rules", {"role": "qa", "operation": "merge"}),
            ("get_skill", {"skill_id": "dev-shutdown"}), ("search_knowledge", {"query": "shutdown"}),
            ("get_dependencies", {"id": "slice-planning"}), ("get_changes_since", {"checkpoint": "EXPORT-01"}),
            ("get_evidence", {"scope": "EXPORT-01"}), ("get_index_health", {}),
            ("get_context", dict(body, budget=True)), ("get_context", dict(body, model_dir="untrusted")),
        ]
        frames = "".join(json.dumps({"jsonrpc": "2.0", "method": "tools/call", "id": i,
                                      "params": {"name": name, "arguments": payload}}) + "\n"
                         for i, (name, payload) in enumerate(requests))
        path = self.root / ".delivery-kit/context.db"
        before = path.read_bytes()
        results = self.cli("mcp", stdin=frames)
        self.assertEqual([result["isError"] for result in results], [False]*8 + [True]*2)
        self.assertIn("references/close.md", results[1]["content"][0]["text"])
        self.assertEqual(before, path.read_bytes())
        (self.root / "AGENTS.md").write_text("# Owner rules\nNew hold.", encoding="utf-8")
        self.assertTrue(self.cli("mcp", stdin=frames)[0]["isError"])
        self.assertIn("New hold.", json.dumps(self.cli(*args)))
        self.assertFalse(self.cli(*args[:-2])["cacheHit"])

    def test_incomplete_rule_dependency_blocks_cli_and_mcp(self):
        (self.root / "rules.md").write_text(
            "---\nid: review\ntype: rule\nmandatory: true\nrequires: [missing-policy]\n---\nWait.",
            encoding="utf-8")
        self.cli("context", "sync", "rules.md")
        self.assertIn("missing-policy", self.cli("context", "get-context", "--task", "review",
                                                 "--role", "qa", success=False))
        request = {"jsonrpc": "2.0", "method": "tools/call", "id": 1,
                   "params": {"name": "get_rules", "arguments": {"role": "qa", "operation": "review"}}}
        self.assertTrue(self.cli("mcp", stdin=json.dumps(request) + "\n")[0]["isError"])

    def test_migrate_and_recover_without_resetting_state(self):
        page = self.root / "facts.md"
        page.write_text("# Orders\nOriginal fact", encoding="utf-8")
        self.cli("knowledge", "index", "facts.md")
        self.cli("context", "migrate")
        self.assertEqual(self.cli("context", "search-knowledge", "--query", "Original")[0]["path"], "facts.md")
        self.cli("coordination", "checkpoint", "EXPORT-01", "--scope", "orders", "--next", "wait",
                 "--hold", "owner pause")
        (self.root / ".delivery-kit/context.db").unlink()
        self.cli("context", "sync", "facts.md")
        delta = self.cli("context", "get-changes-since", "--checkpoint", "EXPORT-01")
        self.assertEqual(delta["checkpoint"]["holds"], ["owner pause"])
        self.assertIn("hold", self.cli("start", "EXPORT-01", success=False).lower())
        page.unlink()
        self.assertIn("facts.md", self.cli("context", "get-index-health")["changed"])
        self.cli("context", "sync", "--defaults-only")
        self.assertFalse(self.cli("context", "search-knowledge", "--query", "OriginalUniqueFact"))

    def test_upgrade_prior_payload_with_owner_overrides_and_preferences(self):
        # Reconstruct a pre-lifecycle install without a current ownership record.
        (self.root / ".delivery-kit/lifecycle/manifest.json").unlink()
        prior = self.root.parent / "prior"
        files = install._source_files(update.PLUGIN_ROOTS[1])
        new = set(install._workflow_paths())
        for relative, source in files.items():
            target = self.root / (install.COMPANION if relative == install.INSTRUCTIONS else relative)
            if relative in new:
                target.unlink()
                continue
            old = prior / source
            old.parent.mkdir(parents=True, exist_ok=True)
            if relative == install.INSTRUCTIONS or relative.name == "kit.py":
                target.write_bytes(b"prior version")
            old.write_bytes(target.read_bytes())
        profile = self.root / ".delivery-kit/preferences.json"
        board = self.root / "TEAMSTAQ-CARDS.md"
        board.write_bytes(b"# Existing board\n")
        profile.write_bytes(json.dumps(dict(tracker="markdown", github="off", dashboard="off",
                                            graphrag="defer", mcp="off", qa_merge="off")).encode())
        saved = {p:p.read_bytes() for p in [board, profile, self.root / ".delivery-kit/state.json"]}
        plan = update._plan(ROOT, prior, self.root)
        self.assertFalse(any(c.action == "conflict" for c in plan))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(update.main([str(self.root), "--baseline", str(prior), "--apply"]), 0)
        self.assertTrue(all(c.action == "already-current" for c in update._plan(ROOT, prior, self.root)))
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), self.override)
        for path, data in saved.items():
            self.assertEqual(path.read_bytes(), data)
        for path in new:
            self.assertEqual((self.root / path).read_bytes(), (ROOT / files[path]).read_bytes())
        self.cli("context", "sync")
        self.assertEqual(self.cli("context", "get-index-health")["status"], "ready")
        partial = prior / files[next(iter(new))]
        partial.parent.mkdir(exist_ok=True, parents=True)
        partial.write_bytes(b"incomplete")
        with self.assertRaisesRegex(install.InstallError, "Incomplete workflow"):
            update._plan(ROOT, prior, self.root)
