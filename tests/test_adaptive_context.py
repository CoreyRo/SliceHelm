"""Exercise lexical confidence and fallback without requiring an installed model."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))

import context_compiler as compiler
import context_store as store


class AdaptiveContextTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        sources = {
            "AGENTS.md": "Require explicit approval before publication.",
            "policy.md": "---\nid: policy\ntype: rule\nmandatory: true\nrequires: [contract]\n---\n"
                         "Retain historical release records.",
            "contract.md": "---\nid: contract\n---\nDo not discard pending holds.",
            ".agents/skills/demo/SKILL.md": "Draft monthly summary charts.",
            "sync.md": "Restore interrupted archive transfers using the saved cursor.",
            "report.md": "Collect error diagnostics and inspect the incident log.",
        }
        for path, text in sources.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf8")
        self.db = store.connect(root)
        self.addCleanup(self.db.close)
        store.sync(self.db, root, list(sources))

    def test_confidence_requires_substantial_overlap_in_searchable_text(self):
        self.assertFalse(compiler.use_vectors(self.db, "Restore interrupted archive transfers"))
        for text in ("archive", "archive archive transfers", "How can I continue a stalled copy?",
                     "Retain historical release records", "Require explicit approval before publication",
                     "Draft monthly summary charts", "archive interrupted transfers " + "x" * 501):
            with self.subTest(text=text):
                self.assertTrue(compiler.use_vectors(self.db, text))

    def test_uncovered_clause_uses_full_ranking_and_preserves_mandates(self):
        task = "Restore interrupted archive transfers and investigate failures"
        self.assertTrue(compiler.use_vectors(self.db, task))
        ids = [store.search(self.db, term)[0] for term in ("transfers", "diagnostics")]
        result = compiler.compile_context(self.db, task, "developer", vector_ids=ids)
        self.assertEqual([], result["missingMandatoryIds"])
        self.assertEqual({"AGENTS.md", "policy", "contract"}, set(result["mandatoryIds"]))
        self.assertEqual({"sync.md", "report.md"},
                         {row["path"] for row in result["passages"] if not row["mandatory"]})
