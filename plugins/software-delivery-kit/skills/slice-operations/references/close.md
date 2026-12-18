# Handoff, review and closure

Follow [card routing](../../department-delegation/SKILL.md). QA sends PM the verdict with evidence for cards and release notes. Reserve QA loops for full regression after slice completion. Verify builds only at milestone completion. One QA owner records [verification evidence](../../verification-evidence/SKILL.md). Retry only affected checks and dependents. Stop testing at pass or a documented blocker.

Reconcile parent, children and dependencies from the [QA handoff](../../department-delegation/SKILL.md) and recorded changes. Across departments and resumes avoid routine polling, duplicate evidence, tests, review and status reads. Revalidate only evidence affected by changed inputs. Preserve required regression, build, approval and release gates.

One accountable reviewer records the exact target head. After acceptance QA signs off and hands back to the project owner by default. Missing, legacy or disabled settings mean no QA merge or opt-in reminders.

- QA may merge only with explicit owner opt-in (`qa_merge=on`), active `github=on` and all gates passed. Honor valid action and target authority without asking again. If absent, paused or revoked, hand back without merging.
- Respect opt-outs, branch protections, required reviews and live checks on the exact head. Pin merge to the reviewed SHA with an expected-head guard or equivalent. Hold if unenforceable or the head changes. For each new head renew review focusing on the delta, revalidate affected evidence and satisfy all gates before merging the newly reviewed SHA.

Record handoff, merge result or blocker. Deployment and release require their own authority. Return to the prior pause and await authorization for the next slice.
