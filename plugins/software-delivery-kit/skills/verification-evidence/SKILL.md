---
name: verification-evidence
description: Plan focused smoke checks, uncovered acceptance testing and integrated verification, and reuse valid evidence across revisions and handoffs.
---

# Verification evidence

Apply only enabled verification stages. Return evidence and gaps to the owner for disabled stages. Do not treat skipped checks as passes. Follow [direct routing](../department-delegation/SKILL.md). Keep these gates distinct.

- Department smoke loop: check changed behavior and dependencies, fix failures and verify affected checks until passing or blocked. Send QA the passing evidence, changed paths and gaps.
- QA card acceptance: quickly exercise only uncovered user paths and failure cases. Never repeat verified smoke. Return defects to the owner.
- After slice completion: integrate and run remaining full regression. Only here does QA loop on fixes and affected dependents. Stop on pass or record blocker, owner, next action and exit criteria.
- Verify builds at milestone completion unless explicitly requested earlier. Match artifact, inputs, toolchain and configuration. Honor clean-build gates. Build success proves no tests.
- Carry scoped QA signoff forward. Preserve independent exact-head review, opt-in merge, release approval, live checks and separate deployment authority per [closure](../slice-operations/references/close.md).

One evidence owner records each independently reusable result before inputs change. Capture criterion IDs, expected/actual outcomes including failures, skips and gaps, revision, source hashes including untracked/generated inputs, fixtures, dependency locks and resolved versions, settings, tools, platform, relevant hardware, command, report and artifact identity. Keep secrets out. Share only approved links. Label previews early for UI feedback. Distinguish observations, automated coverage and approvals.

Before rechecking, identify the changed input, affected criteria and downstream impact. Resolve only missing, conflicting or invalid coverage. Preserve original results across handoffs, branches and unrelated commits. Renew mandatory gates at their required target. The CLI invalidates changed card acceptance. Verify legacy criteria against original evidence. See [commands](https://github.com/CoreyRo/TeamStaq/blob/main/EVIDENCE.md) and [template](https://github.com/CoreyRo/TeamStaq/blob/main/Templates/Evidence.md).
