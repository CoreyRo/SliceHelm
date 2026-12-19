# Import local knowledge from a legacy project

Use this procedure only with knowledge and context enabled, permission to inspect the source and an offline backup you can restore. Stop writers and close the legacy application before preview. Keep administrative records, private discussions, identities, credentials and executable settings out of the selected material. Review the source privately. Automated pattern checks cannot certify it as safe.

## Choose a compatible source

- For a closed legacy harness, select exactly `.coordination/state/harness.sqlite3`. The reader opens SQLite read-only and refuses WAL, shared-memory and rollback journal sidecars. Ask the owner to checkpoint a live database with its own application. Never delete sidecars to make an import pass.
- For a local RAG corpus, select a flat `input` or `documents` folder directly under `.rag`, `.graphrag`, `rag` or `graphrag`. Every member must be a reviewed UTF-8 Markdown, plain text, reStructuredText, JSON or JSON Lines file. A subdirectory, a link or an unsupported member stops the whole preview. You may also select one compatible file, including a SQLite store, directly under those roots. In `output`, select only a compatible file named `documents` or `text_units` with its extension.
- For other locations, use a project-relative [reviewed knowledge export](KNOWLEDGE.md#carry-over-reviewed-knowledge). JSON Lines requires one object per nonblank line, for example `{"id":"route-1","text":"Keep the selected route after refresh."}`. Record IDs must be unique within each collection in a file.
- Direct SQLite reads use ordinary tables named `decisions`, `documents` and `text_units` with supported text fields. Generic `records` are excluded from direct harness and RAG stores. For chunked stores, supply unique `documents(id, path)` rows and `chunks(document_id, start_line, text)` with positive, unique line positions per document. Every document must have chunks and each chunk must belong to one document. A second body in the documents table makes the selection ambiguous. Use a reviewed text export instead.
- Leave provider indexes, embeddings, arbitrary database tables, Parquet, settings and administrative history in the original system. An unsupported or mixed schema requires an owner-reviewed knowledge-only export. Do not redirect the importer at a live service.

A folder accepts up to 128 files. Each import is limited to 32 MiB of input and 10,000 records. The resulting single reference must fit the configured per-file index budget. Existing context plus the reference must fit the total index budget. Split oversized sources into separately approved inputs.

## Preview, approve and verify

Run from the approved project root. Choose one source per operation.

```sh
python -B .delivery-kit/runtime/kit.py migrate preview .coordination/state/harness.sqlite3
python -B .delivery-kit/runtime/kit.py migrate preview .graphrag/input
```

Check the source paths, SHA-256 values, record count, size, destination and existing status. Folder previews list every member with its digest and count. The folder digest represents that ordered inventory. Preview writes nothing. Only after the owner approves the exact selection, use the returned `approval` value for that project and source. The file digest alone cannot authorize the operation.

```sh
python -B .delivery-kit/runtime/kit.py migrate apply .graphrag/input --approve REVIEWED_APPROVAL_VALUE
python -B .delivery-kit/runtime/kit.py context search-knowledge --query "selected route"
```

Apply checks the selection again, writes a historical reference under `.delivery-kit/adopted/` with member paths and hashes, and updates the local context index. It preserves existing reviewed sources. It never imports active rules, enables a provider or runs a model. Compare a known result and the recorded counts with the backup before retiring any old system.

## Recover or retire an import

An unchanged repeat reuses the reference. If a source changes, preview again. If the existing destination differs, preserve both versions and reconcile with the owner. After interruption, compare the reference against the approved data before retrying. To retire an import, rebuild context with the complete reviewed source list excluding the adopted target, verify the old result is absent and keep the private reference until the owner approves its disposal. The legacy source remains untouched.
