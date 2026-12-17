---
name: slice-operations
description: Resolve a Start command for one software delivery slice, verify all cards before implementation, and close against integrated acceptance.
---

# Slice operations

Use when asked to start, steer, or close a named slice. Read its parent, linked decisions, all children, dependencies, and current approval state. A slice is a user-observable outcome with an end-to-end acceptance scenario.

Read `.delivery-kit/preferences.json`. With `tracker=markdown`, resolve and update the slice in root `SLICEHELM-CARDS.md` using [Markdown Kanban](../markdown-kanban/SKILL.md). With `tracker=linear`, use the approved Linear project. Skip disabled integrations when opening the slice, sharing progress, or closing it.

1. Resolve `Start <key>` to one exact parent key or parent record ID. Verify the match and present the scoped outcome, exclusions, and blockers. Flag ambiguity before editing. Keep siblings, unmet prerequisites, and related milestones outside the authorization.
2. Before implementation, reconcile all child cards against the parent scenario. Each card needs a deliverable, acceptance checks and relevant negative cases, owner or assignment status, and genuine dependencies. Include how integrated QA, applicable regression, build validation, user acceptance, and feedback will be collected. Verify the complete set in the project's designated tracker or planning record. Resolve gaps within authorized scope, or report the blocker.
3. Isolate the work on one slice branch when using a branch-based workflow. With `github=off`, use local Git and the project's local review process. With `github=on`, use a GitHub review request when required and authorized. Protect unrelated working changes. Update affected cards and dependency records during work. Recheck the relevant scope when feedback or a blocker changes it and obtain authorization for additions.
4. Card owners perform brief acceptance and code-quality checks. One QA owner verifies the assembled workflow and records integrated results and pending acceptance. Reconcile the parent, children and dependencies from the [QA handoff](../department-delegation/SKILL.md) and recorded changes. Across departments and on resume, skip duplicate tests, review and status reads. If inputs change, revalidate only affected evidence. One accountable reviewer records the exact target head and renews review on a new head, focusing on the delta. Preserve all required regression, build, approval and release gates. Return to the prior pause and await authorization for the next slice.

For `Start EXPORT-01`, verify the filter mapping, CSV response, and download controls are covered. If authorized export access has not been decided and blocks delivery, record the dependency and stop the start. When ready, verify a user can export the current filtered orders and that the file contains only permitted rows.
