---
name: department-delegation
description: Assign scoped software work to functional owners and route evidence-backed events without overlapping ownership.
---

# Direct specialist delegation

One Coordinator owns scope, architecture and sequencing. Assign on-demand specialists directly. Departments group skills and capacity only. No intermediary leads, persistent department chats or worker enrollment. Workers never delegate. Honor holds, approvals and mandatory checks.

Check mode first. Orchestrator takes owner-ready tasks and returns changes, smoke evidence and gaps. Custom applies only enabled stages. Without planning use the brief, without Kanban use task IDs, without orchestration work locally. Coordinator receives status when PM is disabled. Report skipped smoke. Owner handles disabled QA, PRs and release.

Route enabled stages directly or relay host events. PM never tests.

- Coordinator → PM: every owner instruction. With Kanban wait for verified IDs and applicable [slice links](../slice-planning/SKILL.md) before implementation.
- Specialist → PM: `<ID> In progress` when work starts. For non-testable completion include evidence.
- Testable completion → independent QA only: [verified smoke](../verification-evidence/SKILL.md), changes and gaps.
- QA → PM: `<ID> In review` immediately, then `<ID> Pass|Fail <evidence link>`. After failure send defects directly to the responsible specialist.
- PM updates cards and release notes. After readback batch only changed IDs and verified statuses to Coordinator. Escalate decisions and blockers separately. No routine QA copies.

Dispatch ready independent work within host limits and [Normal Work](../normal-work/SKILL.md) or explicit [Swarm](../swarm/SKILL.md) caps, including [optimization](../optimization-coordinator/SKILL.md). Reuse [delta briefs](../context-efficiency/SKILL.md). Give role, ID, outcome, inputs, boundaries, preferences, checks and handoff. One writer per path or resource.

Track owner, state, dependencies, claims and next action per card. Confirm launches, completions and releases by event. Update only affected claims. Preserve holds and unrelated work. [Reconcile stale claims](../pause-resume/SKILL.md) before reassignment. Advance ready work without polling or quotas.
