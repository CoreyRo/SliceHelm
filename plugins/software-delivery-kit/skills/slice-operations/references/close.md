# Handoff, review and closure

Without managed release, stop at owner handoff. Never merge through QA when QA or release is disabled. Preserve independent review, live checks and required approvals in every mode.

Follow [card routing](../../department-delegation/SKILL.md) for handoff and [verification evidence](../../verification-evidence/SKILL.md) for test timing, reuse and evidence ownership.

Use [board reconciliation](../../board-reconciliation/SKILL.md) to reconcile parent, children, milestone and dependencies from recorded changes and QA verdicts. Preserve required regression, build, approval and release gates.

One accountable reviewer records the exact target head. After acceptance QA signs off and hands back to the project owner by default. Missing, legacy or disabled settings mean no QA merge or opt-in reminders.

- QA may merge only with explicit owner opt-in (`qa_merge=on`), active `github=on` and all gates passed. Honor valid action and target authority without asking again. If absent, paused or revoked, hand back without merging.
- Respect opt-outs, branch protections, required reviews and live checks on the exact head. Pin merge to the reviewed SHA with an expected-head guard or equivalent. Hold if unenforceable or the head changes. For each new head renew review focusing on the delta, revalidate affected evidence and satisfy all gates before merging the newly reviewed SHA.

Record handoff, merge result or blocker. Deployment and release require their own authority. Return to the prior pause and await authorization for the next slice.
