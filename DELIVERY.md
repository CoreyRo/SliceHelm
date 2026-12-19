# KIT-01 — One-action onboarding

A team member can paste one request into Codex or run one project-local bootstrap command, then manage and verify a delivery slice in that project.

| Card | Scope and acceptance |
| --- | --- |
| KIT-01.1 | Install and plugin. An isolated Codex profile can install the marketplace plugin, and bootstrap can seed a project safely without a manual clone. |
| KIT-01.2 | Runtime and task management. Initialize a project and persist the full lifecycle of a local task. |
| KIT-01.3 | Knowledge and GraphRAG. Query permitted project evidence and verify index scope. |
| KIT-01.4 | Dashboard. Display the initialized project's tasks and evidence. |
| KIT-01.5 | GitHub and Linear. Connect explicitly approved targets and verify scoped integration behavior. |
| KIT-01.6 | Docs, licenses, and end-to-end acceptance. Document installation and permissions, review licensing, and exercise the complete workflow from a fresh checkout. |
| KIT-01.7 | Coordinator onboarding. A successful setup guides Codex to prefix the Coordinator chat title with a star and continue the handoff in the same chat. Shell users can paste the handoff. |
| KIT-01.8 | GraphRAG setup prompt. The Coordinator explicitly asks whether to set up Microsoft GraphRAG, reviews the docs and a local provider option before execution, and records `deferred` or `verified` according to the outcome. |
| KIT-01.9 | Integrated onboarding verification. Exercise setup from a clean target, check the handoff and consent boundary, and verify preview and basic install still work. |
| KIT-01.10 | Capacity guidance. Document how to measure available capacity and choose worker limits for Normal Work and Swarm. Verify both skills point to the guidance and packaged copies match the canonical skills. |
| KIT-01.11 | Update skill. Install and package `teamstaq-update`. Verify the packaged instructions match the canonical skill, preview changes to a previously installed project, and apply an approved update while preserving local edits and runtime state. |
| KIT-01.12 | Setup preferences. Collect the setup choices together, save them locally, use them when resuming, and support reconfiguration. Exercise MCP opt-out and the Markdown and Linear tracker choices without contacting a remote service. |
| KIT-01.13 | Markdown tracker skill. Install and package `markdown-kanban`. Verify the packaged instructions match the canonical skill and guide users through maintaining the board in `TEAMSTAQ-CARDS.md`. |

## Card 1 onboarding

Follow the [TeamStaq installation guide](INSTALL.md) to bootstrap the current project or install the optional native Codex plugin. The bootstrap configures MCP in the destination project, and Codex loads that configuration after project trust.
Regenerate the packaged skills and templates with `python -B scripts/package_plugin.py` after editing their canonical copies. Check parity with `python -B scripts/package_plugin.py --check`.

# KIT-02 — Repeatable delivery checks (1.2.0)

A team can prepare delivery checks during implementation, reuse matching build outputs, and carry one verified set of results through review and handoff.

| Card | Scope and acceptance |
| --- | --- |
| KIT-02.1 | Prepare QA and delivery in parallel. While implementation is active, use separate ownership for independent preparation, record the inputs each check needs, and reuse an available worker for related follow-up with only the changed context. If reuse is unavailable, pass a scoped handoff to a new worker. |
| KIT-02.2 | Reconcile handoffs. Generate a stable payload for each destination. After publication, read back the destination and record a receipt tied to the observed payload. On retry, skip a confirmed identical update, reconcile a missing receipt against the destination before retrying, and surface conflicting readback for resolution. |
| KIT-02.3 | Reuse isolated builds safely. For a Unity project, key complete build artifacts by source, dependencies, toolchain, target, and configuration. Verify a matching artifact before reuse and rebuild when an input changes or an entry is incomplete or invalid. Run a private, isolated agent playtest and benchmark cold and warm build paths with the same inputs and recorded commands and timings. |
| KIT-02.4 | Verify the exact head. Run fresh affected tests on the integration head even when its build is reused. Record the head, checks, results, and evidence, and perform exactly one authoritative review for that head. Reuse the recorded result on unchanged handoffs and require new checks and review when the head changes. |
| KIT-02.5 | QA signoff is authoritative within its scope. The Coordinator accepts it without a second verification. Carry matching results across retries, handoffs, and resumes without duplicate checks or status reads. Verify only affected gaps and retain all required review and release gates. |

## Integrated acceptance

Build from an empty isolated cache, repeat with identical inputs to verify warm reuse, and record the private agent playtest and benchmark evidence. Apply one handoff linked to the verified revision and evidence to an approved target and confirm it by readback. Retry with unchanged inputs and verify that the duplicate update is skipped.

# KIT-03 — Two-stage verification and optional optimization (1.3.0)

| Card | Scope and acceptance |
| --- | --- |
| KIT-03.1 | Developers record focused checks before handoff. QA trusts matching results, runs integrated acceptance once, and retries only affected checks plus required gates. |
| KIT-03.2 | QA owns merge with explicit owner opt-in and GitHub enabled after all gates pass. Demonstrate that missing authority or a failed gate prevents merge and that release remains separately controlled. |
| KIT-03.3 | Ship the optional optimization-coordinator skill dormant. Explicit activation enables direct coordination across specialist roles for a bounded hill climb. Demonstrate an accepted improvement, a reverted regression, and a stop at the agreed limit. |
| KIT-03.4 | Verify the packaged skills and an integrated handoff, unchanged retry, affected change, and merge decision. Confirm routine delivery leaves optimization dormant. |
| KIT-03.5 | 1.3.1 — Group the sixth preference with setup. Verify No by default, legacy omission and off handing merge back to the owner, rejection of `--qa-merge on` without `github=on`, and authorized QA merge only after all gates pass. |
| KIT-03.6 | 1.3.2 — Load only the guidance needed for the current stage. Verify that handoff, review, and close stop when the close reference or required evidence is missing. Confirm fresh installs and upgrades include the reference, preserve local edits, and reject incomplete packages before writing. |

# KIT-04 — PM-first intake and verification routing

Status: **Complete** · Parent: **Unset** (no clear existing epic or milestone) · Tracker: **DELIVERY.md**

The Coordinator relays every owner request to PM and waits for PM to return card IDs and statuses before assigning work to specialists. PM deduplicates against the backlog, infers an existing epic and milestone independently when clear, and otherwise leaves each unset. PM records scope, acceptance, owner, dependencies and card IDs, but never tests. Tiny requests remain in this flow: PM reports their ID and status to the Coordinator at intake and completion. Specialists report starts to PM. Developers run the smoke loop and hand off only to QA; work without a testable outcome returns to PM for completion review. QA reviews immediately, reuses matching verified checks without repetition, runs quick card UAT and build checks, and returns a verdict to PM with evidence. QA sends defect details directly to the responsible owner and does not run loops outside full regression at slice completion. Exclude generated QA and build folders from knowledge scanning.

| Card | Scope and acceptance |
| --- | --- |
| KIT-04.1 | **Complete.** Coordinator-to-PM intake. Relay every request to PM and wait for IDs/statuses before specialist assignment. PM deduplicates backlog, records scope, acceptance, owner and dependencies, and infers epic and milestone independently only when clear; otherwise leave unset. |
| KIT-04.2 | **Complete.** Tiny request routing. Keep tiny work in PM-first intake. PM reports its ID/status to Coordinator at intake and completion; specialists report starts to PM. PM never tests. |
| KIT-04.3 | **Complete.** Developer smoke and QA review. Developers run the smoke loop and hand off only to QA. Non-testable work returns to PM. QA reviews on receipt, reuses matching verified results, confirms card IDs, performs quick card UAT and build checks, and returns a verdict to PM with card and release-note evidence. QA sends no evidence to the Coordinator. Route defects directly to their owner. |
| KIT-04.4 | **Complete.** Regression timing and status. QA runs no loop outside full regression at slice completion. PM tracks status and reports card IDs/statuses to Coordinator without testing. |
| KIT-04.5 | **Complete.** Knowledge scan exclusions. Exclude generated QA and build folders; verify generated artifacts do not enter knowledge results. |

Completion evidence: `python -B -m unittest discover -s tests -v` — 98 run, 87 passed, 11 skipped (before link-only fix); final package `--check`, `git diff --check`, 92 relative link path checks, and 19 skill frontmatter checks passed. Live end-to-end messaging acceptance and release were not performed.

# KIT-05 — Incremental workflow and evidence reuse

Status: **Implemented locally** · Parent: **Unset** (no clear existing epic or milestone) · Tracker: **DELIVERY.md**

Deduplicate proposed work against existing backlog and preserve only delta changes. Read board state incrementally for scoped intake, scope changes and closure. Keep role context minimal. Preserve evidence fingerprints across unrelated commits; QA performs quick UAT only for uncovered card acceptance. Run full regression after the slice. Build verification belongs at the milestone and supersedes prior card-level builds. Knowledge scans incrementally exclude generated artifacts, logs, caches, dependencies and temporary files. Route evidence to PM; send only verified status to the Coordinator. Record events without boilerplate. Fresh installs and upgrades inherit the workflow.

| Card | Scope and acceptance |
| --- | --- |
| KIT-05.1 | **Implemented locally.** Delta-only backlog updates and worker reuse. Deduplicate scope against existing cards, assign workers only the new or changed requirements, reuse existing IDs where applicable, and reuse workers for related follow-up when available. |
| KIT-05.2 | **Implemented locally.** Incremental board reads and role context. Read the complete scoped board only at intake, scope change and closure; load minimal context for each role. |
| KIT-05.3 | Durable evidence and targeted QA. Evidence fingerprints remain valid across unrelated commits. QA runs quick UAT for uncovered card acceptance only; full regression runs after the slice. |
| KIT-05.4 | **Implemented locally.** Milestone build verification only. Verify builds at milestone level and supersede prior card-level build results. |
| KIT-05.5 | **Implemented locally.** Incremental knowledge exclusions. Target generated artifacts, logs, caches, dependencies and temporary files for exclusion, without rescanning unaffected content. |
| KIT-05.6 | **Implemented locally.** Minimal workflow events and routing. Send evidence to PM, verified status only to the Coordinator, and record events without boilerplate. |
| KIT-05.7 | **Implemented locally.** Install and upgrade inheritance. Fresh installations and upgrades receive the incremental workflow and preserve applicable local state. |

Local implementation evidence on `codex/pm-qa-routing`, based on `2b81edb`: `python -B -m unittest discover -s tests -v` — 89 passed, 11 skipped; skipped-only retry — 5 additional pass; six Windows symlink skips. Fresh-install and upgrade comparison found 47 managed files identical, state preserved, and zero repeat changes. Package parity, skill frontmatter, relative links and whitespace checks passed. No live external routing, independent QA signoff or release is claimed.

# KIT-06 — OpenAI Plugin Directory readiness

The TeamStaq Linear project owns the launch backlog under COR-135 (COR-136 through COR-151). The first decision is the distribution route. Submission and publication require separate owner approval.

# KIT-07 — Workflow intelligence and operational context

Milestone **Workflow Intelligence** · Local implementation and verification · Independent merge review and release remain separate.

| Slice | Children | Outcome and acceptance | Owner |
| --- | --- | --- | --- |
| KIT-07A | KIT-07A.1, KIT-07A.2 | Reconcile incoming feedback and resume the right work after interruption without losing other assignments or lifting holds. | Workflow |
| KIT-07B | KIT-07B.1, KIT-07B.2 | Reuse valid verification and recover approved search results with trustworthy citations. | QA and knowledge |
| KIT-07C | KIT-07C.1, KIT-07C.2, KIT-07C.3 | Install and update the same procedures while preserving project preferences and overrides. | Installation |
| KIT-07D | KIT-07D.1, KIT-07D.2, KIT-07D.3, KIT-07D.4, KIT-07D.5 | Compile role context from local Markdown with all mandatory coverage and opt-in semantic ranking. | Runtime |

| Card | Parent | Milestone | Verified behavior |
| --- | --- | --- | --- |
| KIT-07A.1 | KIT-07A | Workflow Intelligence | Feedback corrections, overlap and tracker reconciliation preserve distinct requirements. |
| KIT-07A.2 | KIT-07A | Workflow Intelligence | Checkpoints retain holds and unrelated active work. Process shutdown is a guided procedure. |
| KIT-07B.1 | KIT-07B | Workflow Intelligence | Acceptance and input changes invalidate affected results. Activity rotation preserves evidence. |
| KIT-07B.2 | KIT-07B | Workflow Intelligence | Known-answer, stale source and interrupted index scenarios pass using local fixtures. |
| KIT-07C.1 | KIT-07C | Workflow Intelligence | Canonical rules, skills, templates and package references pass the consistency audit. |
| KIT-07C.2 | KIT-07C | Workflow Intelligence | Clean setup matches the upgraded managed files. Board, state, preferences and owner overrides survive. |
| KIT-07C.3 | KIT-07C | Workflow Intelligence | Installed CLI and stdio MCP enforce mandatory routing and cache invalidation. |
| KIT-07D.1 | KIT-07D | Workflow Intelligence | FTS5 indexes changed passages and prunes removed sources. |
| KIT-07D.2 | KIT-07D | Workflow Intelligence | Mandatory routes, dependency closure and precedence survive low budgets. |
| KIT-07D.3 | KIT-07D | Workflow Intelligence | Optional ONNX CPU embeddings are reused by content hash. |
| KIT-07D.4 | KIT-07D | Workflow Intelligence | Scoped context and read-only MCP tools use live checkpoint and evidence references. |
| KIT-07D.5 | KIT-07D | Workflow Intelligence | [Retrieval benchmark](CONTEXT.md#measurements-from-the-workflow-upgrade) and migration checks compare matching tasks and sources. |
