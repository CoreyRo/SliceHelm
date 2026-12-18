---
name: verification-evidence
description: Plan and record focused card checks and integrated acceptance evidence for a completed software delivery slice.
---

# Verification evidence

Use to plan evidence before delivery or evaluate whether a slice is ready to close. Read the parent acceptance scenario, changed behavior and relevant risks, revision or build, and available environments.

1. Departments immediately send PM `<ID> In progress`. Report non-testable completion directly to PM. For testable work run a smoke gauntlet, fixing failures and verifying affected checks until passing or blocked. Report blockers to PM. Send passing work, changed paths, checks, results and limitations only to QA.
2. QA immediately sends PM `<ID> In review`. Quickly check only uncovered card UAT requirements. Never repeat verified testing, including department smoke. Verify builds only at milestone completion. On completion immediately send PM `<ID> Pass <evidence link>` or `<ID> Fail <evidence link>` for card and release note updates, then send needed fixes directly to the responsible department. QA sends nothing to the Coordinator. Only full regression uses a QA gauntlet, only after slice completion. During full regression, route failures to owners and verify only affected coverage after fixes until passing or blocked. One QA owner records checks, revision, environment, inputs, expected and observed results and artifact references.
3. Keep evidence fingerprints tied to the inputs, configuration, environment, scenario, and acceptance criteria that determine a result, independently of unrelated commits. Reuse matching results; rerun only when relevant fingerprint inputs change or a mandatory gate requires fresh evidence. At milestone completion reuse build outputs only when their source and dependency inputs, toolchain, and configuration still match the intended build. Rebuild on mismatch or uncertainty. Have QA run integrated tests once for the assembled target. Use that signoff across departments. Follow any project requirement for a clean build.
4. Verify the user workflow end to end, including important failure cases. For iterative interface changes, share a labeled preview while it can still be adjusted. Label whether evidence is from a preview, an automated check, or an observed run.
5. Record passes, failures, skipped checks, blocked checks and pending acceptance in one evidence record. Keep unresolved blockers explicit. Send detailed defects only to the responsible owner. Do not duplicate evidence. Record where verification happened and who accepted it when applicable. Use the selected tracker and approved local evidence records. Skip dashboard publication and GitHub evidence links when the corresponding choices are off. Close only against the agreed acceptance conditions.

## Reuse across retries, handoffs, and resumes

QA signoff is authoritative within its scope. The Coordinator accepts it without a second verification. Reuse the approved pointer to the scoped verdict on handoff. A new chat, owner, or delivery attempt alone requires no new verification. Use the recorded result when the relevant inputs, environment, scenario, and acceptance criteria still match. Carry failures and skips forward with their original status.

Do not poll or reread confirmed status. Wait for a completion event or a concrete change. Send completion events without boilerplate. If evidence is missing, ambiguous, contradictory, or stale, resolve the specific gap with the smallest relevant read or check. Rerun only affected checks and their dependents. Record what changed and link the unaffected results.

Return failures privately to the responsible developer for correction and focused verification. QA retries only affected scenarios and dependents. Stop testing at pass or a concrete blocker. Record the blocker, owner, next action and exit criteria, then resume affected work when unblocked. After acceptance QA signs off and hands back to the project owner unless the owner explicitly opted into [QA merge](../slice-operations/SKILL.md) with `qa_merge=on` and `github=on` and all gates pass. Preserve required fresh integration tests, clean builds, exact-revision review, live release checks, and explicit approvals. A matching build alone proves no test outcome. Renew review for a changed head and satisfy each mandatory gate at its required time.

For `EXPORT-01`, check CSV escaping at the card level. For integrated acceptance, apply a filter in the interface, download the result, and compare exported rows and headers with expected fixture data. Exercise a relevant denial or empty-result case and record the build and outcome.
