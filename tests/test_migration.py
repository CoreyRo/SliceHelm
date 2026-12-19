import io
import json
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "software-delivery-kit" / "runtime"))
import context
import context_store
import knowledge
import migration


class AdoptionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        (self.root / "AGENTS.md").write_text("Respect the owner.", encoding="utf-8")

    def command(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0, migration.run(self.root, list(args)))
        return json.loads(output.getvalue())

    def test_sqlite_read_only_then_search_and_repeat(self):
        source = "exports/legacy.sqlite3"
        path = self.root / source
        path.parent.mkdir(parents=True)
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE decisions(id INTEGER, decision TEXT, rationale TEXT, admin TEXT);
                INSERT INTO decisions VALUES(7,'Use juniper','Local availability','excluded');
                CREATE VIEW records AS SELECT load_extension('unknown') AS text;
            """)
        original = path.read_bytes()
        plan = self.command("preview", source)
        self.assertFalse((self.root / ".delivery-kit").exists())
        self.assertNotIn("juniper", str(plan))
        apply = ("apply", source, "--approve", plan["approval"])
        self.assertTrue(self.command(*apply)["changed"])
        self.assertFalse(self.command(*apply)["changed"])
        self.assertEqual(original, path.read_bytes())
        snapshot = (self.root / plan["target"]).read_text(encoding="utf-8")
        self.assertNotIn("excluded", snapshot)
        self.assertIn(plan["sha256"], snapshot)
        hits = context.query(self.root, "search_knowledge", {"query": "juniper"})
        self.assertIn("juniper", str(hits))
        with closing(context_store.connect(self.root, readonly=True)) as db:
            self.assertEqual(1, db.execute("SELECT count(*) FROM rules").fetchone()[0])

    def test_json_and_markdown_have_no_instruction_authority(self):
        for name, text in (("legacy.json", '{"documents":[{"text":"Marigold"}]}'),
                           ("history.md", "---\ntype: rule\nmandatory: true\n---\nMarigold")):
            (self.root / name).write_text(text, encoding="utf-8")
            plan = self.command("preview", name)
            self.command("apply", name, "--approve", plan["approval"])
        with closing(context_store.connect(self.root, readonly=True)) as db:
            self.assertEqual(1, db.execute("SELECT count(*) FROM rules").fetchone()[0])
            self.assertEqual(2, len(context_store.search(db, "Marigold")))

    def test_changed_sensitive_or_unsupported_inputs_fail_closed(self):
        path = self.root / "source.txt"
        path.write_text("original", encoding="utf-8")
        plan = self.command("preview", path.name)
        path.write_text("changed", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.command("apply", path.name, "--approve", plan["approval"])
        for name, text in (("source.txt", "password=example"), ("data.sql", "DROP TABLE x"),
                           ("data.json", '{"workers":[]}'), ("secret.md", "data"), ("bad.db", "broken")):
            (self.root / name).write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                self.command("preview", name)
        self.assertFalse((self.root / ".delivery-kit").exists())

    def test_interrupted_index_can_retry(self):
        path = self.root / "legacy.txt"
        path.write_text("Approved reference", encoding="utf-8")
        plan = self.command("preview", path.name)
        with patch.object(context_store, "sync", side_effect=sqlite3.OperationalError("disk full")):
            with self.assertRaises(sqlite3.OperationalError):
                migration.adopt(self.root, path.name, plan["approval"])
        self.assertFalse((self.root / plan["target"]).exists())
        self.assertTrue(migration.adopt(self.root, path.name, plan["approval"])["changed"])

    def test_reviewed_scale_discovery_and_budget(self):
        docs = self.root / "docs"
        docs.mkdir()
        for number in range(130):
            (docs / f"{number}.md").write_text("Large\n" * (24000 if number == 0 else 1), encoding="utf-8")
        for folder in ("Library", "Artifacts", ".git", "node_modules", "Generated"):
            (docs / folder).mkdir()
            (docs / folder / "skip.md").write_text("generated", encoding="utf-8")
        files = knowledge.discover(self.root, "docs")["candidates"]
        self.assertEqual(130, len(files))
        self.assertFalse((self.root / ".delivery-kit").exists())
        self.assertEqual(130, knowledge.build_index(self.root, files)["indexed"])
        self.assertEqual(130, knowledge.build_index(self.root, files)["reused"])
        with closing(context_store.connect(self.root)) as db:
            self.assertEqual(130, context_store.sync(db, self.root, files)["changed"])
            (docs / "1.md").write_text("Modified", encoding="utf-8")
            self.assertEqual(129, context_store.sync(db, self.root, files)["reused"])
            limits = self.root / ".delivery-kit/index-limits.json"
            limits.write_text('{"total": 100}', encoding="utf-8")
            with self.assertRaises(ValueError):
                knowledge.build_index(self.root, files)
            with self.assertRaises(ValueError):
                context_store.sync(db, self.root, files)
            self.assertEqual(130, db.execute("SELECT count(*) FROM documents").fetchone()[0])
