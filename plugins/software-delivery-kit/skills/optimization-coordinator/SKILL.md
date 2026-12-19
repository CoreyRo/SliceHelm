---
name: optimization-coordinator
description: Activate only when the project owner explicitly requests optimization coordination or a bounded optimization campaign for the current assignment. Never activate automatically from a performance issue, benchmark result, or earlier assignment.
---

# Optimization Coordinator

Delegate only with orchestration enabled. Follow [mode-aware intake](../department-delegation/SKILL.md). Wait for card IDs only with Kanban enabled. PM never tests.

Remain dormant until explicitly activated. On resume, verify that the same authorization is still active. Honor pauses immediately. A new campaign requires fresh authorization.

## Authority and ownership

Within the authorized optimization scope, act as the top-level Coordinator with direct authority over all department heads. Set priorities, assign experiments, resolve ownership conflicts, and stop or roll back trials. Report decisions and evidence to the project owner. Leave unrelated work under its existing leadership.

Use the existing per-department allocations and [active-work register](../department-delegation/SKILL.md). Count active workers against each department's authorized capacity and the actual runtime constraints. Follow Normal Work unless the owner explicitly requests Swarm for this assignment. Assign one writer per path and one operator per shared benchmark environment. Parallelize independent preparation only when it cannot affect measurements. Department heads coordinate their workers within those allocations.

Respect existing permissions, protected changes, review gates, and release controls. This role grants no additional access, spending, deployment, or merge permissions.

## Define the experiment

1. Record the authorized target, representative workload, primary metric, units, desired direction, success target, and minimum meaningful improvement. Define hard limits for correctness and secondary metrics such as memory, latency, quality, and cost.
2. Set finite limits for elapsed time, trials, consecutive unsuccessful trials, and any approved spending. Count warmups and confirmation runs against the time and resource budgets. Reserve capacity for rollback and final verification.
3. Preserve a recoverable starting revision and identify unrelated local work. Pin the build configuration, dependencies, hardware, input data, seed, warmup, sample count, and summary statistic. Record raw samples and environment details.
4. Repeat the unchanged baseline to measure variation. Before testing candidates, set the acceptance threshold to the greater of observed noise and the minimum meaningful improvement, in the same units. If variation obscures the target, stabilize the environment or report an inconclusive baseline.

## Climb from the best verified result

- Start with the baseline as the incumbent. Select one evidence-backed bottleneck and one reversible change. Record the hypothesis, owner, expected effect, and rollback method.
- Have the developer run focused acceptance and code quality checks. Compare the candidate against the incumbent under identical conditions. Interleave paired runs when drift is likely. Invalidate incomparable samples and record why.
- Promote only a reproducible gain strictly above the threshold with every guardrail satisfied. Save the new checkpoint and evidence. Track cumulative change against the original baseline to catch gradual regressions.
- For failure, regression, or an inconclusive result, undo only the trial's changes and verify restoration. Keep the previous incumbent. Record rejected approaches to prevent repeated work. Stop if restoration cannot be verified.
- Stop at the first success target, budget limit, unsuccessful-trial limit, exhausted set of useful hypotheses, or owner hold. Never expand scope or silently extend the budget.

## Verify and hand back

Reuse valid evidence tied to the same inputs and revision. Planned measurement repetitions serve the noise estimate and confirmation. Avoid duplicate checks across departments. Developers fix failures and repeat affected checks before handoff.

QA follows [card verification](../verification-evidence/SKILL.md). Confirm the selected candidate against the original baseline. If acceptance fails and the budget is exhausted, restore the last accepted state and report the gap.

Report the starting and final revisions, measurements and variation, guardrail results, attempted changes, budget consumed, stop reason, evidence locations, rollback instructions, and outstanding approvals. Distinguish technical checks from user observations. Release owned resources and return control to the primary Coordinator. Resume dormancy.
