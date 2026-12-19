"""Direct legacy migration checks use synthetic, offline stores only."""

from contextlib import closing
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import context
import migration


class DirectMigrationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.path = self.root / migration.HARNESS
        self.path.parent.mkdir(parents=True)
        (self.root / "AGENTS.md").write_text("Owner guidance")

    def create_store(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.executescript("""
                CREATE TABLE documents(id INTEGER, path TEXT);
                INSERT INTO documents VALUES(4,'design/route.md');
                CREATE TABLE chunks(document_id INTEGER, start_line INTEGER, text TEXT);
                INSERT INTO chunks VALUES(4,9,'juniper'),(4,1,'cedar');
                CREATE TABLE records(id INTEGER, text TEXT);
                INSERT INTO records VALUES(9,'administrative history');
                CREATE TABLE users(email TEXT);
                INSERT INTO users VALUES('do-not-index@example.invalid');
                CREATE TABLE decisions(id INTEGER, decision TEXT, admin TEXT);
                INSERT INTO decisions VALUES(12, 'Preserve departure times', 'private notes');
            """)

    def test_closed_store_keeps_provenance_and_excludes_admin(self):
        self.create_store()
        before = self.path.read_bytes()
        report, text = migration.plan(self.root, migration.HARNESS)
        self.assertFalse((self.root / ".delivery-kit").exists())
        self.assertEqual(report["records"], 3)
        self.assertNotIn("juniper", str(report))
        self.assertLess(text.index(b"cedar"), text.index(b"juniper"))
        self.assertIn(b"design/route.md", text)
        self.assertIn(b"id: 4:9", text)
        for excluded in (b"private notes", b"administrative history", b"example.invalid"):
            self.assertNotIn(excluded, text)
        for expected in (True, False):
            result = migration.adopt(self.root, migration.HARNESS, report["approval"])
            self.assertEqual(result["changed"], expected)
        self.assertEqual(before, self.path.read_bytes())
        self.assertIn("juniper", str(context.query(self.root, "search_knowledge", {"query": "juniper"})))

    def test_sidecars_and_ambiguous_joins_are_refused(self):
        self.create_store()
        sidecar = self.path.with_name(self.path.name + "-wal")
        sidecar.touch()
        with self.assertRaisesRegex(ValueError, "checkpointed"):
            migration.plan(self.root, migration.HARNESS)
        sidecar.unlink()
        for sql in ("INSERT INTO chunks VALUES(4,9,'duplicate')",
                    "INSERT INTO chunks VALUES(99,1,'orphan')",
                    "UPDATE documents SET path='users/team.md'",
                    "ALTER TABLE documents ADD COLUMN text TEXT",
                    "ALTER TABLE chunks ADD COLUMN user_id INTEGER",
                    "UPDATE chunks SET text='token=unsafe'"):
            with self.subTest(sql=sql):
                before = self.path.read_bytes()
                with closing(sqlite3.connect(self.path)) as db:
                    db.executescript(sql)
                with self.assertRaises(ValueError):
                    migration.plan(self.root, migration.HARNESS)
                self.path.write_bytes(before)
        self.assertFalse((self.root / ".delivery-kit").exists())

    def test_rag_folder_approval_binds_every_member(self):
        folder = self.root / ".graphrag/input"
        folder.mkdir(parents=True)
        source = folder.relative_to(self.root)
        (folder / "z.md").write_text("Approved bibliography")
        lines = folder / "a.jsonl"
        lines.write_text('{"id":1,"text":"Maple","embedding":[1.2]}\n{"id":2,"text":"Spruce"}')
        report, content = migration.plan(self.root, source)
        self.assertEqual(report["records"], 3)
        self.assertEqual(len(report["sources"]), 2)
        self.assertNotIn(b"embedding", content)
        for member in report["sources"]:
            self.assertIn(member["sha256"].encode(), content)
        extra = folder / "new.txt"
        extra.write_text("Different set")
        with self.assertRaisesRegex(ValueError, "Approval"):
            migration.adopt(self.root, source, report["approval"])
        self.assertFalse((self.root / ".delivery-kit").exists())
        extra.unlink()
        migration.adopt(self.root, source, report["approval"])
        self.assertEqual((self.root / report["target"]).read_bytes(), content)
        self.assertFalse(migration.adopt(self.root, source, report["approval"])["changed"])

    def test_direct_inputs_fail_closed(self):
        for name, value in (
            (".coordination/state/registry.json", '[{"text":"chat"}]'),
            (".rag/input/admin.md", "roster"),
            (".rag/input/a.jsonl", '{"text":"a","text":"b"}'),
            (".rag/input/a.jsonl", '{"id":"a","text":"a"}\n{"id":"a","text":"b"}'),
            (".rag/input/a.jsonl", '{"role":"admin","text":"a"}'),
            (".rag/input/a.jsonl", '{"text":"api_KEY=not-for-import"}'),
            (".rag/input/a.jsonl", '{"text":"a","path":"../outside"}'),
            (".rag/input/file.parquet", "not supported"),
        ):
            with self.subTest(name=name, value=value):
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value)
                with self.assertRaises(ValueError):
                    migration.plan(self.root, path.parent if ".rag/" in name else name)
                path.unlink()
        self.assertFalse((self.root / ".delivery-kit").exists())
