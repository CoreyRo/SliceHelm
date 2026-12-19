---
name: board-reconciliation
description: Reconcile scoped tracker cards with actual ownership, dependencies, implementation, verification and release state.
---

# Board reconciliation

Use this procedure only when `kanban` is enabled. Leave disabled work to the owner.

PM reconciles the [approved tracker](../project-administration/SKILL.md) without testing. Read the whole scoped board at intake, scope changes and closure. Otherwise inspect only changed cards and affected dependencies.

Compare tracker, register, implementation, QA verdicts and release records. Use `coordination reconcile` where available.

- Verify owners of active work. Preserve edits and flag abandoned claims.
- Close verified reviews or finished work only after applicable gates pass. Never infer delivery from a branch or worker exit.
- Check both directions of parent and milestone links. Escalate ambiguous [grouping](../slice-planning/SKILL.md).
- Consolidate duplicates without losing acceptance, references or history. Apply explicit corrections and reconcile affected evidence.
- Remove only proven obsolete blockers. Flag missing, circular or unmet dependencies.

Check current values before authorized edits. Verify readback and [batch receipts](../department-delegation/SKILL.md). Follow [Markdown rules](../markdown-kanban/SKILL.md) where applicable.
