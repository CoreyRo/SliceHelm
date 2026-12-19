---
name: pause-resume
description: Preserve compact durable checkpoints and safely reconcile interrupted or paused authorized delivery before resuming.
---

# Pause, resume and recovery

Use the installed coordination checkpoint and release commands where available, including owner approval for releasing a hold. When a pause, interruption or handoff occurs, stop new affected launches and honor explicit holds. Preserve unrelated active assignments. Keep the project's approved local checkpoint current (use an existing state record where possible), storing only operational references rather than secrets or full logs.

Record:

- Authorized scope, current assignment mode, explicit holds, approvals and restrictions.
- Active and completed cards, owners, execution state, dependencies and blockers.
- Branches and revisions, outstanding saved or unsaved changes.
- Relevant evidence locations and current verdicts.
- Active workers/processes, exclusive resource claims and next safe actions.

On resume read saved preferences first. Confirm resume authority and scope. Compaction, a restart or an unrelated instruction does not lift a hold. Compare the checkpoint with actual repository/worktree and outstanding changes, scoped tracker, worker and process state. Retrieve only missing or conflicting context, preserve completed work and valid evidence, and resolve stale claims before assigning a replacement. Reconcile statuses through [board reconciliation](../board-reconciliation/SKILL.md), evidence through [verification evidence](../verification-evidence/SKILL.md), and update the [active-work register](../department-delegation/SKILL.md) before dispatch.

[Refresh active work](../project-administration/SKILL.md#refresh-active-work) at the next authorized checkpoint. Keep saved and unsaved work in place. For explicit service stops follow [development shutdown](../dev-shutdown/SKILL.md). A pause alone authorizes no destructive operations, termination or release.
