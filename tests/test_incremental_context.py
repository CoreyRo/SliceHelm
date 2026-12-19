import io
import os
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


class IncrementalContextTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.files = {
            "AGENTS.md": "Owner instructions",
            "policy.md": "---\ntype: rule\nmandatory: true\nrequires: [guide]\n---\nRequired",
            "guide.md": "---\nid: guide\n---\nGuide",
            "notes.md": "Fresh",
            "draft.md": "First",
        }
        for name, body in self.files.items():
            (self.root / name).write_text(body, encoding="utf-8")
        self.sync(*self.files)

    def sync(self, *args):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, context.run(self.root, ["sync", *args]))

    def test_incremental_reads_governing_inputs_and_changed_documents(self):
        with patch.object(context_store, "read_source", wraps=context_store.read_source) as read:
            self.sync()
            self.assertCountEqual(["AGENTS.md", "policy.md", "guide.md"],
                                  [call.args[0].name for call in read.call_args_list])
            read.reset_mock()
            (self.root / "draft.md").write_text("Second", encoding="utf-8")
            self.sync()
            self.assertCountEqual(["AGENTS.md", "policy.md", "guide.md", "draft.md"],
                                  [call.args[0].name for call in read.call_args_list])
            read.reset_mock()
            self.sync("--verify-all")
            self.assertCountEqual(self.files, [call.args[0].name for call in read.call_args_list])

    def test_same_size_restored_mtime_still_detected(self):
        notes = self.root / "notes.md"
        knowledge.build_index(self.root, ["notes.md"])
        info = notes.stat()
        notes.write_text("Other", encoding="utf-8")
        os.utime(notes, ns=(info.st_atime_ns, info.st_mtime_ns))
        self.sync()
        self.assertEqual(0, knowledge.build_index(self.root, ["notes.md"])["reused"])
        with closing(context_store.connect(self.root, readonly=True)) as db:
            self.assertTrue(context_store.search(db, "Other"))

    def test_full_integrity_recovers_even_with_matching_metadata(self):
        with closing(context_store.connect(self.root)) as db:
            (self.root / "notes.md").write_text("Other", encoding="utf-8")
            (self.root / "policy.md").write_text("Revised", encoding="utf-8")
            with db:
                for name in ("notes.md", "policy.md"):
                    db.execute("UPDATE documents SET stamp=? WHERE path=?",
                               (context_store.source_stamp(self.root / name), name))
            context.refresh(db, self.root)
            self.assertTrue(context_store.search(db, "Revised"))
            self.assertFalse(context_store.search(db, "Other"))
            context.refresh(db, self.root, verify_all=True)
            self.assertTrue(context_store.search(db, "Other"))
