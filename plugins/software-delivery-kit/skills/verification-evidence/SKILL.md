---
name: verification-evidence
description: Plan and record focused card checks and integrated acceptance evidence for a completed software delivery slice.
---

# Verification evidence

Use to plan evidence before delivery or evaluate whether a slice is ready to close. Read the parent acceptance scenario, changed behavior and relevant risks, revision or build, and available environments.

1. Each card owner briefly checks acceptance and code quality with the narrowest meaningful check. Add a focused regression case when needed. Schedule formal QA, applicable full regression, build validation, and user acceptance for the integrated slice.
2. Assign one owner for the integrated evidence record. Card owners contribute focused results and links. The evidence owner reconciles those inputs and records checks, revision or build identity, environment and inputs, expected and observed results, and artifact references.
3. Reuse incremental build outputs only when their source and dependency inputs, toolchain, and configuration still match the intended build. Rebuild on mismatch or uncertainty. Run fresh integrated tests against the assembled slice and its identified build or revision. Follow any project requirement for a clean build.
4. Verify the user workflow end to end, including important failure cases. For iterative interface changes, share a labeled preview while it can still be adjusted. Label whether evidence is from a preview, an automated check, or an observed run.
5. Report passes, failures, skipped checks, blocked checks, and pending acceptance plainly. Record where verification happened and who accepted it when applicable. Use the selected tracker and approved local evidence records. Skip dashboard publication and GitHub evidence links when the corresponding choices are off. Close only against the agreed acceptance conditions.

For `EXPORT-01`, check CSV escaping at the card level. For integrated acceptance, apply a filter in the interface, download the result, and compare exported rows and headers with expected fixture data. Exercise a relevant denial or empty-result case and record the build and outcome.
