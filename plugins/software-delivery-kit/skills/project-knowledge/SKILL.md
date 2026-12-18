---
name: project-knowledge
description: Find current project decisions and assess likely change impact with scoped source searches and verifiable references.
---

# Project knowledge

Use when asked what has been decided, where behavior is implemented, or which areas a change may affect. Exclude generated QA and build folders at every depth from direct searches, corpus lists and GraphRAG. Apply the runtime knowledge exclusions case-insensitively, including QA, QA-results, QA-reports, QA-artifacts, TestResults, test-results, coverage, build, builds, build-output, dist, bin and obj. Start with the requested question, stable task key or symbol, repository scope, and any named source.

1. Search relevant current records and tracked code by exact key, heading, path, or symbol. Prefer the smallest relevant excerpt and targeted passages; do not load whole histories when a scoped excerpt is sufficient. For incremental indexing, process changed paths only and exclude generated builds, QA logs, caches, dependency trees, and temporary files. Avoid credentials, private runtime state, large generated data, and broad searches that collect unrelated material.
2. Resolve facts through the owning source. Use product records for decisions, the tracker for task status, code for behavior, and verification records for observed results. Label drafts, historical records, and stale summaries. Recheck drift-sensitive claims against the source that owns them.
3. For change impact, start with the actual changed paths or diff. Trace direct callers, consumers, public contracts, configuration, migrations, and relevant tests. Include the reason for each suspected impact and state any visibility gaps.
4. Report findings with a repository-relative path and line or heading when available. Distinguish confirmed references from hypotheses. If maintaining a local lookup index, refresh changed or deleted paths only, leave unaffected content indexed, and verify results against live sources before relying on them.

## Follow the saved knowledge choices

The setup skill asks for GraphRAG and MCP preferences in its grouped prompt. Read `.delivery-kit/preferences.json` before using these integrations. With `mcp=off`, skip MCP configuration and tools. Use direct source search or an approved local CLI where available.

- `graphrag=local` selects an isolated project-local workspace.
- `graphrag=existing` selects an already approved backend whose corpus, access, and provider scope cover this project.
- `graphrag=defer` skips graph preparation, indexing, and queries. Use local literal search or direct source search.

Use the [GraphRAG guide](https://github.com/CoreyRo/SliceHelm/blob/main/04-GraphRAG-and-MCP.md) and [runtime knowledge commands](https://github.com/CoreyRo/SliceHelm/blob/main/KNOWLEDGE.md) for the selected route. Before installing or configuring a provider, disclosing any project data remotely, or incurring possible cost, get explicit consent for the action and explain the provider, data destination, approved inputs, and potential cost. Leave GraphRAG pending while awaiting choices or required consent.

For an approved setup, review an explicit source allowlist and the resolved paths with the owner. Exclude secrets, private state, restricted files, and anything outside the approved list. For a local workspace, prepare it from the approved files with `graph-prepare`, review the prepared inputs and settings, then run `graph-index` using the approved executable and provider. For an already approved backend, confirm its isolation and run an authorized index or refresh of the reviewed corpus there. Run a real graph query against the resulting index. Use a known-answer question that spans two approved sources where possible and check the answer against the originals. Record the approved scope, index result, and query evidence. Report GraphRAG as verified only after observing a successful index and query against that corpus. A synthetic test can validate the workflow separately. If either check is blocked or fails, record it and continue with local literal search or direct source search.

For `EXPORT-01`, find the current definition of an order filter, then trace the shared query, API, and download caller. Test suggestions should identify which observed dependencies make the check relevant.
