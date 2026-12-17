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
- Two-stage gauntlet. Developers record focused checks before handing off only to QA. QA trusts matching results and runs integrated workflow, applicable regression and build validation once per candidate. One [evidence](.agents/skills/verification-evidence/SKILL.md) owner records revision, commands, results and gaps.
- QA sends Main and DevOps one brief testing notice on receipt, then one pass/fail with evidence link at completion. Defect details only to responsible owner. No duplicates.
- Coordinator trusts scoped QA signoff without rechecking. Across retries, handoffs and resumes reuse results matching target, inputs, environment and coverage. Never poll or reread confirmed status. Resolve gaps and conflicts. Retry only affected checks and mandatory gates. Honor required fresh checks.
- Follow project review, merge and release controls. Assign one accountable reviewer to the exact revision. Renew review on change. QA may merge only with explicit owner opt-in (`qa_merge=on`), `github=on` and all target gates passed. Off or missing returns merge to owner. Hold blocked merges and record unmet gates.
- Kit edits preserve generic examples and attribution. Check relative links and skill frontmatter. Installer changes require `python -B -m unittest discover -s tests -v`.
