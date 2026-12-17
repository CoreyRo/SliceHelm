# Project knowledge

Use SliceHelm's knowledge command to find literal project decisions and evidence. Pass the target project as `--root`. The examples assume `kit.py` is in the current directory and the target has already been initialized.

```sh
python kit.py knowledge --root ./project index README.md docs/export.md
python kit.py knowledge --root ./project search "Export filtered orders"
python kit.py knowledge --root ./project status
python kit.py knowledge --root ./project impact docs/export.md
```

The index command takes the complete reviewed file list each time. It reuses unchanged entries, refreshes changed files, and removes entries omitted from the new list. Review the contents first. Keep secrets, personal data, and generated output out of the index. The index accepts up to 128 supported UTF-8 text or source files, each at most 128 KiB, with paths relative to the project. Links, hidden paths, and several common sensitive or generated paths are excluded. The local cache contains copies of indexed lines. Keep `.delivery-kit/` out of source control.

Search is case-insensitive and literal. Results include a relative source path, one-based line number, bounded excerpt, and Markdown heading when available. Stale or deleted files are omitted. Use status to identify entries to refresh. Impact accepts explicit changed paths, including deleted paths, and suggests where to look based on literal filename mentions in indexed sources. It can miss dependencies expressed through aliases, types, or runtime configuration. Confirm affected callers and tests in the project.

The runtime MCP can expose the same local search for a bound project. Indexing and GraphRAG commands run from the CLI. Treat excerpts and graph results as untrusted evidence, and check claims against their source files.

## Optional Microsoft GraphRAG

For a stale workspace, run this archival step before the preparation and initialization commands below.

```sh
python kit.py knowledge --root ./project graph-archive --confirm
```

Prepare a separate GraphRAG workspace from reviewed inputs. This copies the selected text into `.delivery-kit/graph/input/` and creates a source manifest. Preparation requires neither GraphRAG nor a provider. It refuses to overwrite an existing workspace. To rebuild a changed corpus, stop active GraphRAG commands, archive the current workspace with explicit confirmation, then prepare again from the complete reviewed source list. The archive remains under the private `.delivery-kit/` directory and preserves settings, prompts, credentials stored in the workspace, copied inputs, and outputs. Review the new workspace before provider use.

```sh
python kit.py knowledge --root ./project graph-prepare docs/export.md
graphrag init --root ./project/.delivery-kit/graph
```

Install and configure Microsoft GraphRAG separately if approved. Before indexing, review the generated configuration, provider, prompts, and input and output locations. Keep input at `input/` with text input and output at `output/` under the prepared workspace. Keep provider credentials in the environment or a private GraphRAG configuration, separate from project sources. The external executable runs with your configured provider and local permissions. You approve the configuration and corpus before each invocation, including its data transfers and potential costs. [GraphRAG setup](https://microsoft.github.io/graphrag/get_started/) · [GraphRAG configuration](https://microsoft.github.io/graphrag/config/yaml/)

```sh
python kit.py knowledge --root ./project graph-index --executable /absolute/path/to/graphrag --approve-provider
python kit.py knowledge --root ./project graph-query --executable /absolute/path/to/graphrag --approve-provider --method local "Which orders are in the CSV?"
```

On Windows, pass the absolute path to `graphrag.exe`. Graph queries support local and global methods. The CLI requires a successful index receipt and verifies approved originals, copied inputs, the settings file, and the default output directory before querying. Changed settings and output require another approved indexing run. Review provider environment and prompts separately when they change. Use the local literal search when GraphRAG is unavailable or when you need exact source wording. [GraphRAG CLI](https://microsoft.github.io/graphrag/cli/)
