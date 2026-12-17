---
name: department-delegation
description: Assign scoped software work to functional owners and collect evidence-backed handoffs without overlapping ownership.
---

# Department delegation

Use when coordinating a requested assignment across established specialties. Read the parent outcome, current owners, affected interfaces, and acceptance criteria. Where the project has no formal departments, use the existing owners of the affected components.

1. Find the owner accountable for each output. Preserve explicit approvals, pauses, and the agreed execution limit. Refer unresolved ownership or scope conflicts to the coordinator.
2. Give the assignee a compact brief with the parent and card keys, outcome, permitted files and resources, input contracts, dependencies, checks, and expected handoff. Use one writer per path or exclusive resource. Share decision links, relevant excerpts, and the saved integration choices that affect the worker. Use the selected tracker and agreed project channel. Skip dashboard reporting when `dashboard=off`.
3. Reuse an existing worker for related work when the runtime can resume it and its scope and context still fit. Confirm that it received the assignment. When reuse is unavailable, pass the relevant decisions and evidence to the replacement. A persistent worker is a resumable runtime session. Persistence mode is the instruction to continue authorized work through verification and applies even when execution changes hands.
4. Have workers send short updates when they start, change status, encounter a blocker, or finish. Include what changed, the owner and next action if blocked, and links to new evidence. Keep further allocation with the coordinator unless the user delegates that authority.
5. Developers send changed paths, checks, results, evidence links and limitations only to QA. Never copy Main or DevOps on developer evidence. Report resource releases separately. Developing departments perform focused checks, fix defects and verify fixes before handoff. Reserve UAT for the assembled slice. Assign one QA owner for the [integrated gauntlet](../verification-evidence/SKILL.md) and signoff. Hand back to the project owner by default. Delegate [merge](../slice-operations/SKILL.md) only with explicit project owner opt-in (`qa_merge=on` and `github=on`) and all required gates satisfied. Record the revision, covered criteria, verdict, evidence links and gaps. Every department and Coordinator carries that verdict and its limits forward across handoffs and resumes. Do not repeat tests, review or status reads for settled work. Route only missing, conflicting or affected checks back to the owner when evidence is incomplete, contradicts new information or relevant inputs change. Preserve mandatory independent reviews and release controls.

When activated, the Optimization Coordinator may direct work across all departments within the authorized optimization scope only. Share the existing assignment worker budget, ownership locks and resource limits. Activation grants no extra slots, unrelated scope or release authority.

For `EXPORT-01`, assign the service owner the filtered CSV response and its focused checks. Assign the interface owner the download control once the contract is known. Both send evidence only to QA. On receipt of the assembled handoff, QA sends Main and DevOps one short testing notice, then a pass/fail verdict with an approved evidence pointer. Only the responsible owner receives detailed defects. Avoid routine polling and duplicate evidence.
