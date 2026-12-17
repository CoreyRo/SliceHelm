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
| KIT-01.11 | Update skill. Install and package `slicehelm-update`. Verify the packaged instructions match the canonical skill, preview changes to a previously installed project, and apply an approved update while preserving local edits and runtime state. |
| KIT-01.12 | Setup preferences. Collect the setup choices together, save them locally, use them when resuming, and support reconfiguration. Exercise MCP opt-out and the Markdown and Linear tracker choices without contacting a remote service. |
| KIT-01.13 | Markdown tracker skill. Install and package `markdown-kanban`. Verify the packaged instructions match the canonical skill and guide users through maintaining the board in `SLICEHELM-CARDS.md`. |

## Card 1 onboarding

Follow the [SliceHelm installation guide](INSTALL.md) to bootstrap the current project or install the optional native Codex plugin. The bootstrap configures MCP in the destination project, and Codex loads that configuration after project trust.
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
| KIT-03.3 | Ship the optional optimization-coordinator skill dormant. Explicit activation enables direct coordination across all departments for a bounded hill climb. Demonstrate an accepted improvement, a reverted regression, and a stop at the agreed limit. |
| KIT-03.4 | Verify the packaged skills and an integrated handoff, unchanged retry, affected change, and merge decision. Confirm routine delivery leaves optimization dormant. |
| KIT-03.5 | 1.3.1 — Group the sixth preference with setup. Verify No by default, legacy omission and off handing merge back to the owner, rejection of `--qa-merge on` without `github=on`, and authorized QA merge only after all gates pass. |
| KIT-03.6 | 1.3.2 — Load only the guidance needed for the current stage. Verify that handoff, review, and close stop when the close reference or required evidence is missing. Confirm fresh installs and upgrades include the reference, preserve local edits, and reject incomplete packages before writing. |
