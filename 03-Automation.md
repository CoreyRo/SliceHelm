# Automation recipes

Check [workflow features](INSTALL.md#workflow-modes) and integration choices first. Skip disabled responsibilities, including board sync without Kanban and PR preparation without release.

TeamStaq includes project-local cards and activity records, a loopback dashboard, an operational context compiler, an approved-file literal knowledge index, and evidence commands. Start with the [runtime guide](RUNTIME.md) and [operational context guide](CONTEXT.md). Local use needs no external tracker or model provider. The contracts below describe how to extend these features or maintain equivalent records by hand. Confirm the behavior of any adapter before relying on it. External sources and writes require approval for their specific targets.

## Tracker snapshots and deltas

**Contract.** Read authorized parent records and their cards. Normalize to stable provider ID, parent ID, title, state, owner role, and dependency IDs. Include a schema version and collection scope. Store the previous and current complete snapshots and an append-only change record. Omit fields that the dashboard does not need.

**Recipe.** At intake, scope change and closure, read every page of the authorized scope into a temporary snapshot. Otherwise merge only changed cards and affected dependencies into the cached snapshot on completion events. Reject partial reads, duplicate IDs, and scope mismatches. Sort by provider ID and normalize volatile fields before fingerprinting. Compare IDs and normalized fields to identify additions, changes, and records absent from the current scope. Mark absence as deletion only if the provider confirms it. Use an idempotency key derived from the source scope and the canonical fingerprints of both snapshots. Write the snapshot, delta, and cursor together, or stage them and atomically promote a pointer. Replay uses the same key and produces one delta.

**Verify.** Repeat a capture unchanged, change one card, interrupt pagination, and simulate a record moving outside scope. Expect no duplicate deltas, one update, the previous good baseline preserved, and an absence without a deletion claim.

**Manual.** Record the current authorized slice entries in a table and compare stable IDs against the last complete table. Record when and how the table was captured and note absences and errors.

## Dashboard

**Contract.** Render one read-only view of the authorized backlog, owners, blockers, recent evidence, and outstanding decisions. Each item exposes its source link. Show when inputs were observed, whether a source is stale or unavailable, and which revision any check covered.

**Recipe.** Read a single completed tracker snapshot, join current evidence and lease records by stable work ID, and generate the dashboard from the joined data. Display unknown fields as unknown. Keep delivery state from the authoritative tracker and verification status from evidence. Refresh by replacing the rendered view only after the input read and render succeed.

**Verify.** Supply fixtures for a blocked card, failed evidence, an expired lease, and a tracker outage. Check that the dashboard preserves the distinction between these states and links each claim to its input.

**Manual.** Maintain a short status table in the tracker or a shared document. Link evidence and identify the last observation when reporting status.

## Activity leases

**Contract.** A lease records an authorized work ID, worker identifier, owned scope, issue time, expiry, and an opaque token or increasing generation. A lease reports coordination state and does not authorize a worker to expand scope.

**Recipe.** Acquire with an atomic compare-and-set that enforces one live lease per owned scope and the configured worker limit. Renew or release only if the current token matches. Treat expired leases as unknown activity until the coordinator checks whether the worker and its writes have stopped. Reassign scope only after resolving that uncertainty. Keep ownership and status updates tied to the current generation.

**Verify.** Race two acquisitions, let a lease expire, and attempt renewal with an old token after reassignment. Verify one acquisition, an unknown activity state on expiry, and rejection of the stale renewal.

**Manual.** Record assignments, scope, and check-in expectations in a shared list. The coordinator confirms that a worker has stopped or released scope before reusing it.

## Project indexing and impact

**Contract.** Index only approved roots and document types. Record relative path, revision, content fingerprint, and source location for each index entry. Exclude generated files, confidential paths, and unsupported formats. Treat impact results as candidates for review.

**Recipe.** Start from an approved file list. Divide documents into sections with heading or line references and persist entries by path and fingerprint. Compare the reviewed path list with cached metadata, index changed files only and remove omitted paths. Retrieve targeted passages. Map known dependency edges from manifests, imports, or documented interfaces. For a change, show direct matches and traverse known edges to suggest affected owners, components, and checks. Open primary sources to confirm material conclusions.

**Verify.** Rename and remove sample files, update a dependency, and include a disallowed file fixture. Confirm stale entries disappear, suggested impact updates, and disallowed text never enters the index.

**Manual.** Search filenames and text, open the owning source, and follow documented callers or dependents. Record impacted areas and checks in the slice notes.

## Operational context compilation

**Contract.** Markdown owns project rules and decisions, and local delivery records own execution state. A project-local SQLite index represents reviewed sources, cited passages, metadata and explicit relationships. Mandatory instructions must survive retrieval budgets. Local checkpoints and evidence remain recoverable independently of the index.

**Recipe.** Synchronize installed governing Markdown and kit-owned skills together with the complete additional reviewed Markdown list. Reuse unchanged passage hashes and embeddings, remove deleted sources and invalidate retrieval caches when the corpus changes. Use `context get-context` with the task, role, operation and optional scope and budget. Resolve mandatory rules and their dependencies deterministically, then select relevant keyword and optional semantic passages under the role's context budget. Record estimated tokens, latency, mandatory coverage and cache reuse through the CLI. The read-only MCP context tools retrieve equivalent scoped information; run synchronization and migration through the CLI. See [operational context](CONTEXT.md) for the command and tool contract.

**Verify.** Use identical representative tasks across roles and compare selected instructions and citations against governing Markdown. Change a required rule, remove a source, and simulate unavailable vector retrieval. Confirm applicable mandatory instructions remain present, stale context is refreshed or rejected, the relevant citations are current, and FTS5 remains available. Treat token savings and context estimates as secondary to complete mandatory rule coverage and task correctness.

**Manual.** Read the governing rules, applicable skills and current checkpoint for the authorized scope, then retrieve targeted source excerpts. Continue with local literal search if an index or optional integration is unavailable.

## Content fingerprints and test evidence

**Contract.** Identify evidence with the tested revision, relevant input fingerprints, test command, tool and environment versions, exit status, and report reference. Preserve pass, fail, skip, and error counts where the reporter supplies them.

**Recipe.** Hash ordered relative paths and file bytes with a stable algorithm, such as SHA-256. Include relevant configuration and dependency lockfiles in the input set. Store the declared inputs and hash recipe version. Parse the test runner's structured output using its documented format. Check for incompatible versions, missing reports, truncated runs, and conflicting exit status before classifying the result. Invalidate only coverage affected by changed inputs, settings or environment. Unrelated commits preserve valid results. Keep revision-specific approvals separate. Keep builds, test reports, and user acceptance evidence independently attributable.

**Verify.** Shuffle the input order, modify a tracked input, and parse passing, failing, skipped, and malformed fixtures. Expect a stable fingerprint after reshuffling, an updated one after modification, and missing or malformed output reported as unverified.

**Manual.** Record the exact revision or snapshot, inputs, command, exit status, and observed report summary. Read the failed or skipped results and attach the report reference.

## Git integration

**Contract.** Bind a slice ID, base revision, head revision, and review link to the current evidence. Read working-tree state before changing anything. Keep uncommitted changes, private paths, and unrelated work outside release records.

**Recipe.** Use the project's Git and review procedures to resolve the actual base and head. Compare the intended change against the reviewed base, collect changed paths for impact analysis, and check that evidence covers the intended head. If the review platform changes the integration revision, resolve the new revision and run its applicable verification. Leave staging, push, merge, tag, and release actions behind the existing approval rules. For any specifically authorized write, verify its target and revision and confirm the resulting state. Retry by checking the existing result before creating a duplicate review or record.

**Verify.** Use disposable fixtures for a dirty tree, moved head, changed base, and repeated delivery event. Verify that user changes are preserved, stale evidence is visible, and duplicate events leave one delivery record.

**Manual.** Capture the intended base and head, review their change range, tie reports to the reviewed revision, and confirm the integrated revision through the project's normal review process.
