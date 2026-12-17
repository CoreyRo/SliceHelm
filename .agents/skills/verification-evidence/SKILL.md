---
name: verification-evidence
description: Plan and record focused card checks and integrated acceptance evidence for a completed software delivery slice.
---

# Verification evidence

Use to plan evidence before delivery or evaluate whether a slice is ready to close. Read the parent acceptance scenario, changed behavior and relevant risks, revision or build, and available environments.

1. Each card owner briefly checks acceptance and code quality with the narrowest meaningful check. Add a focused regression case when needed. Schedule formal QA, applicable full regression, build validation, and user acceptance for the integrated slice.
2. Reuse evidence when revision, environment, data, and exercised behavior still support the same claim. Rerun affected checks after relevant changes. Record the check, revision or build, environment and inputs, expected and observed result, and artifact reference when available.
3. Verify the user workflow end to end, including important failure cases. For iterative interface changes, share a labeled preview while it can still be adjusted. Label whether evidence is from a preview, an automated check, or an observed run.
4. Report passes, failures, skipped checks, blocked checks, and pending acceptance plainly. Record where verification happened and who accepted it when applicable. Use the selected tracker and approved local evidence records. Skip dashboard publication and GitHub evidence links when the corresponding choices are off. Close only against the agreed acceptance conditions.

For `EXPORT-01`, check CSV escaping at the card level. For integrated acceptance, apply a filter in the interface, download the result, and compare exported rows and headers with expected fixture data. Exercise a relevant denial or empty-result case and record the build and outcome.
