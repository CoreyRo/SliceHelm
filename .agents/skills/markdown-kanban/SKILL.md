---
name: markdown-kanban
description: Review a SliceHelm Markdown board, recommend ready cards for an authorized slice, or update authorized cards by exact ID.
---

# Markdown Kanban

Use when asked to review a local Markdown board, find ready work, or update a named card. Read the project's `.delivery-kit/preferences.json` to confirm the selected tracker and reread it on resume. Use this workflow with `tracker` set to `markdown`. Read `SLICEHELM-CARDS.md` at the project root as the board of record. If the settings or board are missing, report what is missing and use the installation or reconfiguration workflow if authorized. Keep board status in the Markdown board. On a switch to Linear, use the selected tracker and leave the Markdown board intact.

The default board uses a level-two heading `## [SLICE-ID] — [User outcome]` for each parent and a level-three heading `### [SLICE-ID.1] — [Testable scenario]` for each child. Replace bracketed placeholders with stable, unique IDs and meaningful titles. Card metadata uses the bullet labels `Parent`, `Status`, `Owner`, `Blocked by`, and `Acceptance`. A parent has `Parent: none` and an `Integrated evidence` field. A child names its parent ID in `Parent` and has an `Evidence` field.

## Review a slice

1. Resolve the authorized parent by exact ID. Read the parent section and child sections whose `Parent` fields name that ID. Use other sections only to verify declared prerequisites. Report a missing or duplicate ID and avoid changes until the affected cards are unambiguous.
2. Group the scoped cards by their recorded status: `backlog`, `ready`, `in_progress`, `review`, `done`, or `blocked`. Report readiness separately from recorded status. Walk each candidate's IDs in `Blocked by`, including transitive prerequisites. A value of `none` indicates that the card lists no prerequisites. Flag missing IDs, cycles with the affected chain, and prerequisites that have yet to reach `done`. Treat each as a blocker even when a card is marked ready.
3. Check the project's WIP limits and current assignments before recommending work. Count active work across the scope to which each limit applies. Recommend the highest-priority eligible card in the authorized slice, using board order when priority is unspecified. If capacity is exhausted or no card qualifies, report why. A recommendation leaves card status and assignments as recorded and does not start execution. Follow the slice authorization workflow before implementing a card.

## Update a card

1. Confirm that the request authorizes the exact card and change. Verify the current status, dependency state, and any evidence relevant to the transition. A board review or readiness request authorizes a report.
2. Reread the file immediately before editing. Find the card by its heading ID and patch only the requested bullet values, using the existing labels, status vocabulary, and Markdown syntax. Preserve formatting and concurrent changes elsewhere. If the target values changed or the edit precondition fails, reread and reconcile with the new state before attempting an update. Report a conflict when the intended change remains ambiguous.
3. Reread to verify the resulting section and report its ID, status, and any evidence or blockers. Update parent status only when that change is authorized and the integrated acceptance evidence supports it.

Card owners record brief acceptance and code-quality checks for their own work. At integrated slice acceptance, record formal QA, applicable full regression, build validation, and user acceptance against the parent workflow. Use each `Acceptance` scenario to identify what to check. Record the observed result and an evidence link or path in the child's `Evidence` field for card checks or in the parent's `Integrated evidence` field for slice checks.
