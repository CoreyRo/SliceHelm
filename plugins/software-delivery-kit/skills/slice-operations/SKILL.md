---
name: slice-operations
description: Start, steer or close one software delivery slice. Verify all cards before implementation and close against integrated acceptance.
---

# Slice operations

Read `.delivery-kit/preferences.json`. Resolve and update `tracker=markdown` in root `SLICEHELM-CARDS.md` via [Markdown Kanban](../markdown-kanban/SKILL.md), or `tracker=linear` in approved Linear. Skip disabled integrations throughout.

Relay every new instruction to PM and wait for card IDs before assigning work. PM checks backlog coverage first, reuses matching cards and creates only missing work. Infer existing epic and milestone independently, leaving unknown links unset. PM never tests. Immediately send the Coordinator only IDs and statuses after intake and whenever PM work finishes.

Read the complete scoped board only at intake, scope changes and closure. Between events read only changed cards and affected dependencies. PM sends only card IDs and verified statuses to the Coordinator.

1. Match `Start <key>` to one exact parent key or ID. Read parent, linked decisions, children, dependencies and approvals. Present observable outcome, exclusions and blockers. Resolve ambiguity before edits. Exclude siblings, unmet prerequisites and related milestones.
2. Before implementation verify all cards against end-to-end acceptance in the designated tracker or plan. Require deliverables, checks, relevant negative cases, ownership or assignment status and genuine dependencies. Plan uncovered card UAT, full regression after slice completion, build verification only at milestone completion and feedback. Resolve authorized gaps or report blockers.
3. Preserve unrelated changes. Use one slice branch in branching workflows. With `github=off` use local Git and review. With `github=on` request GitHub review when required and authorized. Update affected cards and dependencies. Reassess scope after feedback or blocker changes. Obtain approval for additions.
4. Departments immediately send PM `<ID> In progress`. Report non-testable completion directly to PM. For testable work run a smoke gauntlet, fixing failures and verifying affected checks until passing or blocked. Report blockers to PM. Send passing work, changed paths, checks, results and limitations only to QA.

## Handoff, review and closure only

Read and follow [closure rules](references/close.md) before these stages. If unavailable, report the blocker and pause these stages. Never merge without reading them. QA merge defaults off. Require explicit owner opt-in (`qa_merge=on`), `github=on`, valid authority, all gates and a merge guard pinned to the exact reviewed head SHA. Hold on head change. Deployment and release require separate authority.

For `Start EXPORT-01`, verify filters, CSV response and download controls. Record blocking access decisions as dependencies and halt start until resolved. Confirm filtered exports contain only permitted rows.
