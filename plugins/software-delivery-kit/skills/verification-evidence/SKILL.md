---
name: verification-evidence
description: Plan and record focused card checks and integrated acceptance evidence for a completed software delivery slice.
---

# Verification evidence

Use to plan evidence before delivery or evaluate whether a slice is ready to close. Read the parent acceptance scenario, changed behavior and relevant risks, revision or build, and available environments.

1. Each developing department checks its own card criteria and code quality, fixes defects and reruns affected focused checks before handoff. Add a focused regression case when needed. Report unresolved blockers instead of handing off failed work as ready. Do not run per-card UAT.
2. Once the slice is assembled, one QA owner runs the integrated gauntlet and maintains its evidence record. Cover the parent scenario, applicable full regression, build validation, end-to-end UAT and feedback. Developers send focused results and links only to QA, never in parallel to Main or DevOps. On receipt of the assembled handoff, QA sends Main and DevOps one short testing notice. The evidence owner reconciles those inputs and records checks, revision or build identity, environment and inputs, expected and observed results, and artifact references.
3. Reuse incremental build outputs only when their source and dependency inputs, toolchain, and configuration still match the intended build. Rebuild on mismatch or uncertainty. Have QA run integrated tests once for the assembled target. Use that signoff across departments. Follow any project requirement for a clean build.
4. Verify the user workflow end to end, including important failure cases. For iterative interface changes, share a labeled preview while it can still be adjusted. Label whether evidence is from a preview, an automated check, or an observed run.
5. Record passes, failures, skipped checks, blocked checks and pending acceptance in one evidence record. QA sends Main and DevOps only the pass/fail verdict and an approved evidence pointer after testing. Keep unresolved blockers explicit. Send detailed defects only to the responsible owner. Do not duplicate evidence. Record where verification happened and who accepted it when applicable. Use the selected tracker and approved local evidence records. Skip dashboard publication and GitHub evidence links when the corresponding choices are off. Close only against the agreed acceptance conditions.

## Reuse across retries, handoffs, and resumes

QA signoff is authoritative within its scope. The Coordinator accepts it without a second verification. Reuse the approved pointer to the scoped verdict on handoff. A new chat, owner, or delivery attempt alone requires no new verification. Use the recorded result when the required revision or artifact, relevant inputs, environment, scenario, and acceptance criteria still match. Carry failures and skips forward with their original status.

Do not poll or reread confirmed status. Wait for a completion event or a concrete change. If evidence is missing, ambiguous, contradictory, or stale, resolve the specific gap with the smallest relevant read or check. Rerun only affected checks and their dependents. Record what changed and link the unaffected results.

Return failures privately to the responsible developer for correction and focused verification. QA retries only affected scenarios and dependents. Stop testing at pass or a concrete blocker. Record the blocker, owner, next action and exit criteria, then resume affected work when unblocked. After acceptance QA signs off and hands back to the project owner unless the owner explicitly opted into [QA merge](../slice-operations/SKILL.md) with `qa_merge=on` and `github=on` and all gates pass. Preserve required fresh integration tests, clean builds, exact-revision review, live release checks, and explicit approvals. A matching build alone proves no test outcome. Renew review for a changed head and satisfy each mandatory gate at its required time.

For `EXPORT-01`, check CSV escaping at the card level. For integrated acceptance, apply a filter in the interface, download the result, and compare exported rows and headers with expected fixture data. Exercise a relevant denial or empty-result case and record the build and outcome.
