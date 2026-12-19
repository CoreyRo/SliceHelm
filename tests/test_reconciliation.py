"""Instruction reconciliation against disposable project roots."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import instructions


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.override, self.owner, self.companion = [self.root / p for p in instructions.FILES]

    def command(self, *args):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(0, instructions.run(self.root, list(args)))
        return json.loads(output.getvalue())

    def test_reviewed_shadow_cleanup_preserves_prose_and_restores_bytes(self):
        self.override.write_bytes(b"TeamStaq REPORT format=brief\n")
        keep = (b"Never publish without review.\r\n" * 2 +
                b"<!--\r\nTeamStaq report format = hidden\r\n-->\r\n"
                b"```text\r\nTeamStaq report format = example\r\n```\r\n"
                b"TeamStaq test command = example --verbose\r\n")
        self.owner.write_bytes(keep + b"TeamStaq report format = long\r\n")
        self.companion.write_bytes(b"TeamStaq report format = detailed\n")
        before = instructions.snapshot(self.root)
        args = ("reconcile", "--migrate", "--resolve-shadows")
        self.assertFalse(self.command(*args[:2])["migration"])
        report = self.command(*args)
        self.assertEqual("brief", report["effective"]["report format"]["value"])
        self.assertEqual([self.owner.name], [item["path"] for item in report["migration"]])
        self.assertFalse((self.root / ".delivery-kit").exists())
        token = report["snapshot"]
        self.command(*args, "--snapshot", token, "--apply")
        self.assertEqual(keep, self.owner.read_bytes())
        self.assertEqual(before[self.companion.name], self.companion.read_text())
        self.assertFalse(self.command(*args)["migration"])
        self.command("restore", "--snapshot", token, "--apply")
        self.assertEqual(before, instructions.snapshot(self.root))

    def test_cleanup_approval_cannot_cross_modes(self):
        self.override.write_text("TeamStaq report format = brief\n")
        self.owner.write_text("TeamStaq report format = long\n")
        before = instructions.snapshot(self.root)
        ordinary = ("reconcile", "--migrate")
        expanded = (*ordinary, "--resolve-shadows")
        for preview, apply in ((ordinary, expanded), (expanded, ordinary)):
            token = self.command(*preview)["snapshot"]
            with self.assertRaisesRegex(ValueError, "current preview"):
                self.command(*apply, "--snapshot", token, "--apply")
        self.assertEqual(before, instructions.snapshot(self.root))
        self.assertFalse((self.root / ".delivery-kit").exists())

    def test_conflicts_require_a_decision_and_never_modify_sources(self):
        self.override.write_text("TeamStaq report format = brief\n")
        self.owner.write_text("TeamStaq report format = long\nqa_merge=on\n"
                              "TeamStaq report language = French\nTeamStaq report language = English\n")
        before = instructions.snapshot(self.root)
        args = ("reconcile", "--migrate", "--resolve-shadows")
        plan = self.command(*args)
        gate, preference = plan["review"]
        self.assertIn("qa_merge=off", gate["action"])
        self.assertIn("AGENTS.md:3", preference["action"])
        self.assertIn("AGENTS.md:4", preference["action"])
        with self.assertRaisesRegex(ValueError, "AGENTS.md:2"):
            self.command(*args, "--apply", "--snapshot", plan["snapshot"])
        self.assertEqual(before, instructions.snapshot(self.root))

    def test_stale_line_numbers_never_hide_owner_rules(self):
        self.override.write_text("TeamStaq report format = brief\n")
        self.owner.write_text("TeamStaq report format = long\n")
        stale = dict(path=self.owner.name, text="Keep the work paused.", start_line=1)
        with self.assertRaisesRegex(ValueError, "Stale instruction"):
            instructions.resolve(dict(passages=[stale]), self.root)

    def test_syntax_variants_are_preserved_on_disk(self):
        self.owner.write_text("TeamStaq report language = French\nTeamStaq report LANGUAGE=French\n")
        plan = self.command("audit")
        self.assertEqual(1, len(plan["omitted"]))
        self.assertFalse(plan["migration"])
