"""Optional local semantic ranking for the context index."""

import hashlib
import logging
import sqlite3
from functools import lru_cache
from pathlib import Path


_LOGGER = logging.getLogger(__name__)
_DIMENSIONS = 384
_BATCH_SIZE = 16
_MODEL_FORMAT = "bge-small-en-v1.5/cls/l2/f32/512/v1"
_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def model_key(model_dir):
    """Identify a complete local model and its embedding pipeline by content."""
    if not model_dir:
        return None
    digest = hashlib.sha256(_MODEL_FORMAT.encode("ascii"))
    try:
        for filename in ("tokenizer.json", "model.onnx"):
            digest.update(filename.encode("ascii"))
            file_digest = hashlib.sha256()
            with (Path(model_dir) / filename).open("rb") as source:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    file_digest.update(block)
            digest.update(file_digest.digest())
    except OSError:
        return None
    return f"{_MODEL_FORMAT}:{digest.hexdigest()}"


def _load_sqlite_vec(db):
    try:
        db.execute("SELECT vec_version()").fetchone()
        return True
    except sqlite3.OperationalError:
        pass
    try:
        import sqlite_vec

        db.enable_load_extension(True)
        try:
            sqlite_vec.load(db)
        finally:
            db.enable_load_extension(False)
        db.execute("SELECT vec_version()").fetchone()
        return True
    except Exception as exc:
        # Optional native imports or SQLite builds may raise different errors.
        _LOGGER.debug("sqlite-vec unavailable (%s)", type(exc).__name__)
        return False


class _BgeEncoder:
    def __init__(self, model_dir):
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.np = np
        directory = Path(model_dir)
        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=512)
        pad_id = self.tokenizer.token_to_id("[PAD]")
        if pad_id is None:
            raise ValueError("BGE tokenizer lacks a padding token")
        self.tokenizer.enable_padding(direction="right", pad_id=pad_id, pad_token="[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(directory / "model.onnx"), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.inputs = self.session.get_inputs()
        self.outputs = {output.name for output in self.session.get_outputs()}
        self.output_name = "last_hidden_state" if "last_hidden_state" in self.outputs else "sentence_embedding"
        if self.output_name not in self.outputs:
            raise ValueError("BGE model has no supported embedding output")

    def embed(self, texts):
        np = self.np
        tokens = self.tokenizer.encode_batch(texts)
        fields = {"input_ids": "ids", "attention_mask": "attention_mask", "token_type_ids": "type_ids"}
        inputs = {
            item.name: np.asarray(
                [getattr(token, fields[item.name]) for token in tokens],
                dtype=np.int32 if item.type == "tensor(int32)" else np.int64,
            )
            for item in self.inputs
        }
        output = self.session.run([self.output_name], inputs)[0]
        if self.output_name == "last_hidden_state":
            output = output[:, 0, :]
        if output.shape != (len(texts), _DIMENSIONS):
            raise ValueError("Unexpected BGE embedding shape")
        output = output.astype(np.float32)
        norms = np.linalg.norm(output, axis=1, keepdims=True)
        if not np.isfinite(output).all() or not np.isfinite(norms).all() or (norms == 0).any():
            raise ValueError("Invalid BGE embedding")
        return [row.astype("<f4").tobytes() for row in output / norms]


@lru_cache(maxsize=1)
def _load_model(model_dir, key):
    # Key by model content so a replaced export never reuses the old session.
    return _BgeEncoder(model_dir)


def sync_vectors(db, model_dir):
    """Cache missing content hashes for the local model. Return the inserted count."""
    key = model_key(model_dir)
    if key is None or not _load_sqlite_vec(db):
        return 0
    pending = db.execute(
        """SELECT DISTINCT c.hash, c.text FROM chunks c
           WHERE NOT EXISTS (SELECT 1 FROM embeddings e WHERE e.hash = c.hash AND e.model = ?)
           ORDER BY c.hash""",
        (key,),
    ).fetchall()
    try:
        encoder = _load_model(str(Path(model_dir).resolve()), key) if pending else None
    except Exception as exc:
        # Optional native dependencies and malformed/incompatible model exports.
        _LOGGER.debug("Local embedding model unavailable (%s)", type(exc).__name__)
        return 0

    db.execute("SAVEPOINT context_vector_sync")
    inserted = 0
    try:
        for start in range(0, len(pending), _BATCH_SIZE):
            batch = pending[start:start + _BATCH_SIZE]
            try:
                vectors = encoder.embed([row["text"] for row in batch])
                if len(vectors) != len(batch) or any(len(vector) != _DIMENSIONS * 4 for vector in vectors):
                    raise ValueError("Unexpected embedding batch")
            except Exception as exc:
                _LOGGER.debug("Local embedding inference unavailable (%s)", type(exc).__name__)
                db.execute("ROLLBACK TO context_vector_sync")
                return 0
            cursor = db.executemany(
                "INSERT INTO embeddings(hash, model, vector) VALUES (?, ?, ?) ON CONFLICT(hash, model) DO NOTHING",
                [(row["hash"], key, vector) for row, vector in zip(batch, vectors)],
            )
            inserted += cursor.rowcount
        db.execute("DELETE FROM embeddings WHERE NOT EXISTS (SELECT 1 FROM chunks c WHERE c.hash = embeddings.hash)")
    except BaseException:
        db.execute("ROLLBACK TO context_vector_sync")
        raise
    finally:
        db.execute("RELEASE context_vector_sync")
    return inserted


def search_vectors(db, query, model_dir, limit=20):
    """Return ordered live chunk IDs, or an empty list when semantic search is unavailable."""
    if not query.strip() or limit <= 0:
        return []
    key = model_key(model_dir)
    if key is None or not _load_sqlite_vec(db):
        return []
    if not db.execute("SELECT 1 FROM embeddings WHERE model = ? LIMIT 1", (key,)).fetchone():
        return []
    try:
        vector, = _load_model(str(Path(model_dir).resolve()), key).embed([_QUERY_PREFIX + query])
    except Exception as exc:
        _LOGGER.debug("Local query embedding unavailable (%s)", type(exc).__name__)
        return []
    try:
        rows = db.execute(
            """SELECT c.id FROM chunks c JOIN embeddings e ON c.hash = e.hash
               WHERE e.model = ? ORDER BY vec_distance_cosine(e.vector, ?), c.id LIMIT ?""",
            (key, vector, limit),
        ).fetchall()
    except sqlite3.OperationalError as exc:
        _LOGGER.debug("Local vector ranking unavailable (%s)", type(exc).__name__)
        return []
    return [int(row[0]) for row in rows]
