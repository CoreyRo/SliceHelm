# AGENTS.md

## Coordinator chat

Make this chat primary Coordinator during setup. Direct future owner requests here. At initialization and resume ensure exactly one leading ⭐ in its title. Use [administration](.agents/skills/project-administration/SKILL.md) for supported titles and connector changes (apply authorized changes once, verify by readback).

## Project preferences

Before setup, ask all six choices together. Use [setup](plugins/software-delivery-kit/skills/delivery-kit-setup/SKILL.md) to save and handle owner-requested changes. Sixth question “May QA merge approved changes after all gates pass?” Default **No** (`qa_merge=off`). CLI `--qa-merge off` or `--qa-merge on`. Enabling requires `github=on`.
On resume read `.delivery-kit/preferences.json` before integrations. For `tracker=markdown` use [Markdown Kanban](.agents/skills/markdown-kanban/SKILL.md) at root `SLICEHELM-CARDS.md`, for `tracker=linear` use approved Linear project. Respect tracker ownership, approvals and status.
`github=off` prohibits GitHub actions and PR handling (local Git allowed), `dashboard=off` generation and reports, `mcp=off` configuration and calls. Follow [GraphRAG routing](.agents/skills/project-knowledge/SKILL.md), using direct or local literal search for `graphrag=defer`.
Honor existing authorization only within its scope. Remote project actions, provider setup, disclosure, costs and release require separate authority unless already granted. Only the owner handles credentials.

## Project workflow

- Read README and applicable file instructions. Project rules and authorized scope override defaults. Preserve edits. Keep changes small around one end-to-end outcome with normal entry, expected result, exclusions and observable acceptance.
- Before [delegation](.agents/skills/department-delegation/SKILL.md) (worker reuse and handoffs), confirm approval, independent readiness, dependencies, exclusive ownership and available capacity. Normal Work caps active subagents at four per chat. Explicit Swarm allows seven when useful or higher configured capacity. Stricter host/user limits prevail.
- Optional top-level [optimization-coordinator](.agents/skills/optimization-coordinator/SKILL.md) requires explicit owner activation to coordinate all departments directly within approved scope and budget via [bounded hill climbing](02-Delivery.md#optional-optimization).
- Read the complete scoped board at intake, scope changes and closure only. Between events retrieve changed cards and affected dependencies. Never rescan the backlog routinely.
- Reuse available workers where practical. Start with role-specific instructions, source excerpts and acceptance criteria. Fetch details on demand without inheriting whole chats. After assignment send only changed requirements, dependencies, blockers and decisions. Never resend the packet.
- Fingerprint relevant inputs, configuration, environment and coverage. Preserve matching evidence across unrelated commits. Recheck only invalidated coverage. Keep exact-revision review, approval and release gates separate.
- Use completion events instead of polling. PM reports only verified statuses and card IDs to Coordinator. Omit staffing and procedural boilerplate.
- Index only changed files. Exclude generated builds, QA artifacts, logs, caches, dependencies and temporary files. Retrieve targeted passages.
- Coordinator relays every new instruction to PM and waits for card IDs before assigning work. PM checks the backlog first, reuses coverage and creates only missing cards. Infer an existing epic and milestone independently. Leave uncertain links unset. PM never tests. Immediately send only IDs and statuses to Coordinator after intake and whenever PM work finishes.
- Departments immediately send PM "'`<ID> In progress`. Report non-testable completion directly to PM. For testable work, run the smoke gauntlet (check, fix, verify affected checks until passing or blocked). Hand passing work and evidence only to QA.
- QA immediately sends PM `<ID> In review`, then `<ID> Pass` or `<ID> Fail` with an evidence link for PM to update cards and release notes. QA sends nothing to Coordinator. Send fixes directly to the responsible department after reporting failure. Never repeat verified tests, including smoke checks. QA runs quick uncovered card UAT. Start full regression only after slice completion. Only full regression uses a QA loop. Verify builds only at milestone completion.
- One [evidence](.agents/skills/verification-evidence/SKILL.md) owner records revision, commands, results and gaps.
- Coordinator trusts scoped QA signoff without rechecking. Across retries, handoffs and resumes reuse results matching target, inputs, environment and coverage. Never poll or reread confirmed status. Resolve gaps and conflicts. Hold gates lacking valid evidence. A gate requiring a new target invalidates only its own coverage.
- Follow project review, merge and release controls. Assign one accountable reviewer to the exact revision. Renew review on change. QA may merge only with explicit owner opt-in (`qa_merge=on`), `github=on` and all target gates passed. Off or missing returns merge to owner. Hold blocked merges and record unmet gates.
- Kit edits preserve generic examples and attribution. Check relative links and skill frontmatter. Installer changes require `python -B -m unittest discover -s tests -v`.
