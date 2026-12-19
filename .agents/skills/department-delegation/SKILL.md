---
name: department-delegation
description: Assign scoped software work to functional owners and route evidence-backed events without overlapping ownership.
---

# Department delegation

Check saved mode first. PM never tests. Apply the default routes below only to enabled features.

- Orchestrator takes authorized tasks directly. Confirm outcome, acceptance, constraints and dependencies. Coordinate developers, smoke changes and return changes, evidence and gaps to the owner. No managed planning, board, PM, independent QA, PR or release.
- Custom uses only selected features. Without planning use the supplied brief. Without PM the Coordinator receives status. Without Kanban use task references and skip tracker gates. Without orchestration keep execution local. Without smoke report coverage gaps. Without QA send evidence to the owner. Without release return PR and release work to the owner. Never infer approval.
- Preserve explicit holds, reviews and mandatory checks. A disabled responsibility stays with the owner.

- Coordinator → PM: every owner instruction. Wait for verified IDs and [slice links](../slice-planning/SKILL.md) before dispatch.
- Department → PM: `<ID> In progress` on receipt. For non-testable completion include evidence.
- Testable completion → QA only: [verified smoke](../verification-evidence/SKILL.md), changes and gaps.
- QA → PM: `<ID> In review` immediately, then `<ID> Pass|Fail <evidence link>`. After failure send defects directly to the responsible department.
- PM updates cards and release notes. After readback batch only changed IDs and verified statuses to Coordinator. Escalate decisions and blockers separately. No routine QA copies.

Coordinator owns architecture, scope and sequencing. Dispatch independent ready work promptly within approvals, host capacity and [Normal Work](../normal-work/SKILL.md) or explicit [Swarm](../swarm/SKILL.md). Reuse workers with [delta briefs](../context-efficiency/SKILL.md). Specify outcome, parent/card, inputs, boundaries, preferences, checks and handoff. One writer or operator per exclusive path or resource.

Track card, owner, state, dependencies, claims and next action in the local register. Verify launches, receipt, completion and releases. Update only the matching entry per event. Preserve other assignments and holds. Advance ready work and refill useful capacity without quotas or polling. [Reconcile stale claims](../pause-resume/SKILL.md) before reassignment. Explicit [optimization](../optimization-coordinator/SKILL.md) shares these limits and grants no extra authority.
