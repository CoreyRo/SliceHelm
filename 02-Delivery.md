# Deliver a vertical slice

A slice lets a user achieve an observable outcome through normal inputs. Group work by product outcomes such as reporting or account management. Prioritize the next slice using feedback and actual dependencies. A milestone is an optional outcome marker.

## Plan the requested outcome

Create a [parent entry and scenario cards](Templates/Slice.md) in the chosen tracker. Verify that the parent links to its scenario cards, each card has an owner and an observable check, and the acceptance workflow covers the complete slice. Add a blocker link only where the work genuinely depends on it. Verify scope and approval before starting any card. Start in routine delivery mode and split work only where owners can make independent progress within distinct write scopes. Before launching workers, check usable capacity, prerequisites, and exclusive ownership of paths and shared resources. Use specialized parallel coordination only with owner authorization. Reuse workers for related follow-ups when the host supports resuming them. Send brief updates about changes and blockers, with links to new evidence.

**Worked example** · **EXPORT-01** · Export filtered orders as CSV

| Example card | User scenario | Observable check |
| --- | --- | --- |
| EXPORT-01.1 | From an orders list with two statuses, apply one filter and select Export CSV | The downloaded CSV has the agreed headers and exactly the matching rows |
| EXPORT-01.2 | Export an orders list whose matching order includes a comma and a line break in a text field | Opening the download with a CSV parser preserves the field as a single value |
| EXPORT-01.3 | Apply a filter with zero matches and select Export CSV | The download contains the agreed headers and no data rows |

Each card is scoped through the normal interface. The latter two extend the basic export flow and depend on it. Confirm with the owner whether the first scenario alone is sufficient for an initial release or whether all three belong in the approved slice. Decisions about behavior belong in the brief or parent record.

## Build and check

Use a two-stage gauntlet. Developers complete step 1 before handoff. QA owns integrated verification in steps 2 and 3.

Developers send the handoff only to QA. On receipt, QA sends Main and DevOps one brief testing notice, then one pass/fail result with an evidence link when testing ends. Send defect details only to the responsible owner. Do not duplicate reports.

1. Each card owner checks their acceptance scenario, reviews the changes for code quality and scope, and records focused results. Share a focused demo when feedback can still change the approach.
2. QA trusts matching developer evidence and runs integrated tests once against the assembled revision or build. Accept its recorded result across handoffs. Repeat only affected checks when relevant inputs change or a required gate calls for a new run. Incremental builds can reuse outputs whose source, dependencies, toolchain, and configuration still match. Use a clean build when the project requires it. For the example, load a known set of orders, apply a filter, export, parse the file, and verify its headers and rows against the filtered list. Exercise the other approved scenarios through the same interface.
3. Record applicable formal QA, build validation, full regression, and user acceptance once the slice is integrated. Run narrow checks first. Distinguish automated results, actual workflow observations, and user acceptance. One evidence owner collects the card results and integrated checks in the slice record. Preserve output references and record unavailable or skipped checks. Resolve material gaps with the owner before recording delivery.
4. Prepare the [pull request](Templates/Pull-Request.md) or equivalent review record and link the [evidence](Templates/Evidence.md). Assign one accountable reviewer to the exact target revision. If it changes, review the new head and rerun affected checks. QA may merge only with explicit owner opt-in (`qa_merge=on`), `github=on`, and all applicable review, merge, and release gates satisfied for the target. If the preference is off or absent, including on older installations, QA hands the merge back to the owner. Hold any blocked merge and record the unmet gate. Merge authority alone grants no release authority. Apply authorized tracker or review updates once and verify by reading back at the owning destination. Skip disabled integrations and use approved local records where applicable. Record the resulting revision and any remaining authorized work. Use a brief [retrospective](Templates/Retrospective.md) to inform the next owner-approved slice.

## Optional optimization

The top-level [optimization-coordinator](.agents/skills/optimization-coordinator/SKILL.md) stays dormant until the owner explicitly activates it for a scoped goal. It can then coordinate all departments directly under existing capacity and ownership limits.

Use bounded hill climbing. Set a baseline, metric, minimum improvement, correctness constraints, and time or trial limit. Change one variable at a time and compare under matching conditions. Keep a candidate only if it clears the threshold and preserves every constraint. Revert only the experimental change otherwise. Stop at the goal, a plateau, or the limit, whichever comes first. Report the best verified result and return to dormancy. Existing QA and release rules still apply.
