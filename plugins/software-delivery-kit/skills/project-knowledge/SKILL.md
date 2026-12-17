---
name: project-knowledge
description: Find current project decisions and assess likely change impact with scoped source searches and verifiable references.
---

# Project knowledge

Use when asked what has been decided, where behavior is implemented, or which areas a change may affect. Start with the requested question, stable task key or symbol, repository scope, and any named source.

1. Search relevant current records and tracked code by exact key, heading, path, or symbol. Prefer the smallest relevant excerpt. Avoid credentials, private runtime state, large generated data, and broad searches that collect unrelated material.
2. Resolve facts through the owning source. Use product records for decisions, the tracker for task status, code for behavior, and verification records for observed results. Label drafts, historical records, and stale summaries. Recheck drift-sensitive claims against the source that owns them.
3. For change impact, start with the actual changed paths or diff. Trace direct callers, consumers, public contracts, configuration, migrations, and relevant tests. Include the reason for each suspected impact and state any visibility gaps.
4. Report findings with a repository-relative path and line or heading when available. Distinguish confirmed references from hypotheses. If maintaining a local lookup index, refresh changed or deleted paths and verify results against live sources before relying on them.

For `EXPORT-01`, find the current definition of an order filter, then trace the shared query, API, and download caller. Test suggestions should identify which observed dependencies make the check relevant.
