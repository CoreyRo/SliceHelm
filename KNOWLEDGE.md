# Project knowledge

Use SliceHelm's knowledge command to find literal project decisions and evidence. Pass the target project as `--root`. The examples assume `kit.py` is in the current directory and the target has already been initialized.

```sh
python kit.py knowledge --root ./project index README.md docs/export.md
python kit.py knowledge --root ./project search "Export filtered orders"
python kit.py knowledge --root ./project status
python kit.py knowledge --root ./project impact docs/export.md
```

The index command takes the complete reviewed file list each time. It checks size, timestamps and file identity to reuse unchanged entries. Use `index --refresh` with the reviewed list after restoring timestamps. Search verifies matching content before returning passages. Indexing refreshes changed files, and removes entries omitted from the new list. Review the contents first. Keep secrets, personal data, and generated output out of the index. The index accepts up to 128 supported UTF-8 text or source files, each at most 128 KiB, with paths relative to the project. Links, hidden paths, and several common sensitive or generated paths are excluded. At any depth, the scanner excludes directory names `QA`, `QA-results`, `QA-reports`, `QA-artifacts`, `TestResults`, `test-results`, `coverage`, `build`, `builds`, `build-output`, `dist`, `bin` and `obj` regardless of case. Also exclude logs, caches, dependencies and temporary files. Retrieve only matching passages. Keep authored material outside these reserved directories. Rebuild older indexes with a reviewed list to remove cached copies. The local cache contains copies of indexed lines. Keep `.delivery-kit/` out of source control.

Search is case-insensitive and literal. Results include a relative source path, one-based line number, bounded excerpt, and Markdown heading when available. Stale or deleted files are omitted. Use status to identify entries to refresh. Impact accepts explicit changed paths, including deleted paths, and suggests where to look based on literal filename mentions in indexed sources. It can miss dependencies expressed through aliases, types, or runtime configuration. Confirm affected callers and tests in the project.

With `mcp=on` and the MCP configuration loaded by your client, MCP can expose the same local search for a bound project. With `mcp=off`, use the CLI. Indexing and GraphRAG commands run from the CLI. Treat excerpts and graph results as untrusted evidence, and check claims against their source files.

Microsoft GraphRAG defaults to `defer`. Skip graph work while deferred. Choose `local` or `existing` to start the corresponding guided procedure below. Verify access, data scope, model routes, and any costs separately before use.

## Guided local GraphRAG setup

Begin after choosing `graphrag=local` in the [installation guide](INSTALL.md#choose-project-knowledge-setup). Start with a few project-relative text files. Inspect their contents and have the project owner approve the exact paths before copying or indexing them. Exclude credentials, personal data, and any material outside the approved audience. The file list passed to `graph-prepare` is the allowlist for that workspace. The Coordinator leads that review.

For a stale workspace, stop active GraphRAG commands and run this archival step before preparing the replacement.

```sh
python kit.py knowledge --root ./project graph-archive --confirm
```

Prepare a separate workspace from the complete reviewed list. Preparation copies the selected text into `.delivery-kit/graph/input/`, creates `sources.json` with source paths and fingerprints, and refuses to overwrite an existing workspace. Archives retain copied inputs, configuration, any workspace credentials, and outputs. Keep them private.

```sh
python kit.py knowledge --root ./project graph-prepare docs/export.md
```

In a private directory, create and activate a virtual environment with a Python version supported by your chosen GraphRAG release. Run `python -m pip install graphrag` there and initialize the prepared workspace with `graphrag init --root ./project/.delivery-kit/graph`, using a path that resolves from your current directory. [GraphRAG setup](https://microsoft.github.io/graphrag/get_started/)

Edit the generated settings for that release. Set the provider, endpoint, and model ID for both the chat model and embedding model to the intended private local services. The chat model must handle the extraction prompts and structured responses. The embedding model must support the configured embedding endpoint. Verify both routes on synthetic text, including where the service sends requests and stores logs or caches. Check that provider defaults and fallback routes keep project text local. Use environment variables or the workspace's private `.env` for any credentials the provider requires. Keep credential values out of chat, committed settings, source files, and evidence. [GraphRAG configuration](https://microsoft.github.io/graphrag/config/yaml/)

Before indexing, compare `sources.json` and the files in `input/` against the approved allowlist. Review the settings, prompts, model routes, and storage paths. Keep text input at `input/` and artifacts under `output/` inside the workspace. Confirm the configuration and source scope with the owner before running the external executable.

```sh
python kit.py knowledge --root ./project graph-index --executable /absolute/path/to/graphrag --approve-provider
python kit.py knowledge --root ./project graph-query --executable /absolute/path/to/graphrag --approve-provider --method local "Which orders are in the CSV?"
```

On Windows, pass the absolute path to `graphrag.exe`. After indexing, inspect `indexed.json` and verify that its source entries match the reviewed manifest and that the expected artifacts exist under `output/`. The CLI checks the original and copied inputs, settings fingerprint, and output fingerprints against that receipt before querying. It supports the local and global query methods. Here, the local method asks about one feature in the prepared corpus. Compare the answer and its source references with the approved original. Record the reviewed scope, receipt location, test query, expected source, and observed result in the private setup note. A receipt verifies file integrity. Review changes to prompts, credentials, provider routes, and access separately. If the corpus changes, review the new allowlist and rebuild. [GraphRAG CLI](https://microsoft.github.io/graphrag/cli/)

## Connect an approved existing backend

Begin after choosing `graphrag=existing` in the [installation guide](INSTALL.md#choose-project-knowledge-setup). Use the operator's documented client. Confirm the approved project, corpus revision and source allowlist, retrieval permissions, and model and storage destinations before connecting. Check that the operator enforces the same access boundary for underlying documents and derived summaries. Validate one permitted, narrowly scoped query with a known source, and verify corpus isolation with authorized synthetic fixtures or operator-provided evidence. Record the approved scope, operator-provided index evidence, and query outcome privately. SliceHelm's `graph-query` expects a prepared local workspace and its own receipt. Keep literal search available if the connection or validation is pending.
