# Optional local semantic retrieval

TeamStaq's context compiler can augment keyword retrieval with local BGE embeddings. Semantic retrieval is optional and applies only to eligible indexed passages. Required rules, source authority, explicit dependencies and acceptance gates remain deterministic.

With a configured local model, adaptive retrieval skips embedding calls for strong keyword matches. Use `--retrieval hybrid` to request both routes or `--retrieval keyword` to skip vectors. Adaptive retrieval never enables a provider.

## Prepare the local model

Use a Python environment with optional packages `numpy`, `onnxruntime` (CPU), `tokenizers>=0.21,<1` and `sqlite-vec==0.1.9`. These support the tested local BGE model; the tokenizers 1.0 API is incompatible with the current encoder. Installation of these packages and obtaining model files are separate opt-in actions. The runtime never installs packages or downloads models. In an approved, isolated environment, install the optional dependencies with:

```sh
python -m pip install numpy onnxruntime "tokenizers>=0.21,<1" "sqlite-vec==0.1.9"
```

For an approved local model directory, obtain the matching `tokenizer.json` and self-contained `onnx/model.onnx` from [BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) (MIT). Put these files together as `tokenizer.json` and `model.onnx`, and retain their source revision and trusted hashes. Keep model directories outside the indexed corpus. Synchronize the existing approved context sources and populate vectors:

```sh
python kit.py context --root ./project sync --model-dir /approved/model-directory
python kit.py context --root ./project get-context --task "Export filtered orders" --role developer --model-dir /approved/model-directory
```

Use the approved `TEAMSTAQ_MODEL_DIR` environment variable for a configured read-only MCP server's semantic retrieval. Populate vectors with the CLI before querying through MCP. Omit the model directory to use keyword retrieval alone. Additional CLI and MCP examples are in [operational context](CONTEXT.md).

## Indexing and ranking

- Inference uses ONNX Runtime's CPU provider. Passages are limited to 512 tokens. The encoder normalizes the 384-dimensional CLS embedding and applies the model's retrieval instruction to queries only. Matching passage hashes share one stored vector per model fingerprint.
- The fingerprint covers both model and tokenizer contents and the encoding format. Changing either file requires embedding the live passages again for the new fingerprint. Deleted content is removed during synchronization when no indexed passage references its hash. Existing matching embeddings are reused.
- SQLite-vec ranks eligible live chunk IDs by cosine distance, with ID as a stable tie-breaker. The context compiler combines semantic and keyword ranks and applies its authority and budget constraints. Vector search cannot authorize an action.
- Extensions load only on a configured semantic retrieval connection, then extension loading is disabled. Missing dependencies, unsupported extension loading or incompatible model files leave keyword retrieval available. Optional backend diagnostics use debug logging and omit query text and model file contents.

The vector stage performs exact ranking over the local indexed set, without requiring a vector server. Its CPU cost grows with the indexed passages, so measure relevant recall and retrieval latency before adopting it for large projects.

After updating sources or the local model, synchronize the reviewed corpus using the desired model directory. Check the model fingerprint and number of new embeddings, then run representative `get-context` queries. Inspect the reported `ranking` and compare relevant citations with an FTS5-only run and the live Markdown. If optional dependencies, model files, or extension loading are unavailable, continue with FTS5 and governing sources. Successful vector generation alone does not establish retrieval quality.

## Runtime interface

`context_vectors.model_key(model_dir)` yields a content-based fingerprint or `None`. `context_vectors.sync_vectors(db, model_dir)` populates missing passage embeddings and returns the inserted count. `context_vectors.search_vectors(db, query, model_dir, limit=20)` ranks live chunk IDs and returns an empty list when semantic ranking is unavailable. The caller supplies the context index's SQLite connection and maintains keyword fallback and source provenance.

References: [sqlite-vec Python integration](https://alexgarcia.xyz/sqlite-vec/python.html), [ONNX Runtime Python API](https://onnxruntime.ai/docs/api/python/api_summary.html), and the [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5).
