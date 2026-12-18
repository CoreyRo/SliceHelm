import math
import sqlite3
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/software-delivery-kit/runtime"))
import context_vectors


def _vector(first, second):
    return struct.pack("<384f", first, second, *([0] * 382))


def _cosine_distance(left, right):
    a = struct.unpack("<384f", left)
    b = struct.unpack("<384f", right)
    numerator = sum(x * y for x, y in zip(a, b))
    return 1 - numerator / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


class _FakeEncoder:
    def __init__(self):
        self.calls = []

    def embed(self, texts):
        self.calls.append(texts)
        return [_vector(1, 0) if "export" in text or "download" in text else _vector(0, 1) for text in texts]


class ContextVectorsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.model = Path(directory.name)
        (self.model / "model.onnx").write_bytes(b"test-only-model")
        (self.model / "tokenizer.json").write_text("{}", encoding="utf-8")
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            CREATE TABLE chunks(id INTEGER PRIMARY KEY, text TEXT, hash TEXT);
            CREATE TABLE embeddings(hash TEXT, model TEXT, vector BLOB, PRIMARY KEY(hash, model));
            INSERT INTO chunks VALUES (1, 'export orders', 'a'), (2, 'configure alerts', 'b'), (3, 'export orders', 'a');
        """)
        self.db.create_function("vec_distance_cosine", 2, _cosine_distance)
        self.db.create_function("vec_version", 0, lambda: "fake")
        self.encoder = _FakeEncoder()
        model_patch = patch.object(context_vectors, "_load_model", return_value=self.encoder)
        self.loader = model_patch.start()
        self.addCleanup(model_patch.stop)

    def test_rank_duplicates_and_reuse_unchanged_content(self):
        self.assertEqual(context_vectors.sync_vectors(self.db, self.model), 2)
        self.assertEqual(self.encoder.calls, [["export orders", "configure alerts"]])
        self.assertEqual(context_vectors.sync_vectors(self.db, self.model), 0)
        self.assertEqual(self.loader.call_count, 1)
        self.assertEqual(context_vectors.search_vectors(self.db, "download", self.model), [1, 3, 2])
        self.assertEqual(context_vectors.search_vectors(self.db, "download", self.model, 1), [1])
        self.assertTrue(self.encoder.calls[-1][0].startswith(context_vectors._QUERY_PREFIX))

    def test_new_content_and_removed_passages(self):
        context_vectors.sync_vectors(self.db, self.model)
        self.db.execute("DELETE FROM chunks WHERE id IN (1, 3)")
        self.db.execute("INSERT INTO chunks VALUES (4, 'download records', 'c')")
        self.assertEqual(context_vectors.sync_vectors(self.db, self.model), 1)
        self.assertEqual(self.encoder.calls[-1], ["download records"])
        self.assertEqual([row[0] for row in self.db.execute("SELECT hash FROM embeddings ORDER BY hash")], ["b", "c"])
        self.assertEqual(context_vectors.search_vectors(self.db, "download", self.model), [4, 2])

    def test_model_fingerprint_uses_file_content_and_excludes_stale_model(self):
        initial = context_vectors.model_key(self.model)
        context_vectors.sync_vectors(self.db, self.model)
        (self.model / "model.onnx").write_bytes(b"test-only-other")
        self.assertNotEqual(context_vectors.model_key(self.model), initial)
        self.assertEqual(context_vectors.search_vectors(self.db, "download", self.model), [])
        self.assertEqual(context_vectors.sync_vectors(self.db, self.model), 2)
        self.assertEqual(context_vectors.search_vectors(self.db, "download", self.model), [1, 3, 2])
        (self.model / "tokenizer.json").unlink()
        self.assertIsNone(context_vectors.model_key(self.model))
        self.assertEqual(context_vectors.search_vectors(self.db, "download", self.model), [])

    def test_disabled_and_unavailable_backend(self):
        self.assertEqual(context_vectors.sync_vectors(self.db, None), 0)
        self.assertEqual(context_vectors.search_vectors(self.db, "download", None), [])
        with patch.object(context_vectors, "_load_sqlite_vec", return_value=False):
            self.assertEqual(context_vectors.sync_vectors(self.db, self.model), 0)
            self.assertEqual(context_vectors.search_vectors(self.db, "download", self.model), [])
        self.loader.assert_not_called()
        self.loader.side_effect = ImportError("optional dependencies missing")
        self.assertEqual(context_vectors.sync_vectors(self.db, self.model), 0)
        self.assertEqual(context_vectors.search_vectors(self.db, "download", self.model), [])

    def test_inference_failure_rolls_back_batches(self):
        for index in range(4, 24):
            self.db.execute("INSERT INTO chunks VALUES (?, 'export orders', ?)", (index, str(index)))
        with patch.object(self.encoder, "embed", side_effect=[[_vector(1, 0)] * 16, RuntimeError("bad model")]):
            self.assertEqual(context_vectors.sync_vectors(self.db, self.model), 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM embeddings").fetchone()[0], 0)
        self.assertEqual(context_vectors.sync_vectors(self.db, self.model), 22)
        with patch.object(self.encoder, "embed", side_effect=RuntimeError("bad model")):
            self.assertEqual(context_vectors.search_vectors(self.db, "download", self.model), [])


if __name__ == "__main__":
    unittest.main()
