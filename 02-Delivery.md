# Deliver a vertical slice

A slice lets a user achieve an observable outcome through normal inputs. Group work by product outcomes such as reporting or account management. Prioritize the next slice using feedback and actual dependencies. A milestone is an optional outcome marker.

## Plan the requested outcome

The Coordinator relays every instruction to PM and waits for card IDs before assigning work. PM searches the backlog by outcome and acceptance criteria, reuses matching IDs and creates [cards](Templates/Slice.md) only for uncovered scope. Infer the existing epic and milestone independently from related work. Leave an uncertain parent or milestone unset. PM never performs testing. After intake and whenever PM work finishes, immediately send the Coordinator only card IDs and statuses, for example "'`EXPORT-01.1 Ready`.

Verify that the parent links to its scenario cards, each card has an owner and an observable check, and the acceptance workflow covers the complete slice. Add a blocker link only where the work genuinely depends on it. Verify scope and approval before starting any card. Start in routine delivery mode and split work only where owners can make independent progress within distinct write scopes. Before launching workers, check usable capacity, prerequisites, and exclusive ownership of paths and shared resources. Use specialized parallel coordination only with owner authorization. Reuse workers for related follow-ups when the host supports resuming them. Send brief updates about changes and blockers, with links to new evidence.

- Read the complete scoped board at intake, scope changes and closure only. Between events retrieve changed cards and affected dependencies. Never rescan the backlog routinely.
- Reuse available workers where practical. Start with role-specific instructions, source excerpts and acceptance criteria. Fetch details on demand without inheriting whole chats. After assignment send only changed requirements, dependencies, blockers and decisions. Never resend the packet.
- Fingerprint relevant inputs, configuration, environment and coverage. Preserve matching evidence across unrelated commits. Recheck only invalidated coverage. Keep exact-revision review, approval and release gates separate.
- Use completion events instead of polling. PM reports only verified statuses and card IDs to Coordinator. Omit staffing and procedural boilerplate.
- Index only changed files. Exclude generated builds, QA artifacts, logs, caches, dependencies and temporary files. Retrieve targeted passages.

**Worked example** · **EXPORT-01** · Export filtered orders as CSV

| Example card | User scenario | Observable check |
| --- | --- | --- |
| EXPORT-01.1 | From an orders list with two statuses, apply one filter and select Export CSV | The downloaded CSV has the agreed headers and exactly the matching rows |
| EXPORT-01.2 | Export an orders list whose matching order includes a comma and a line break in a text field | Opening the download with a CSV parser preserves the field as a single value |
| EXPORT-01.3 | Apply a filter with zero matches and select Export CSV | The download contains the agreed headers and no data rows |

Each card is scoped through the normal interface. The latter two extend the basic export flow and depend on it. Confirm with the owner whether the first scenario alone is sufficient for an initial release or whether all three belong in the approved slice. Decisions about behavior belong in the brief or parent record.

## Build and check

Keep status messages separate from evidence. Send each transition once, immediately, using just the card ID and status.

1. The department sends PM "'`EXPORT-01.1 In progress` on receipt. For non-testable work, report completion directly to PM. For testable work, run focused acceptance and quality smoke checks, fix failures and verify affected checks until passing or blocked. Report blockers to PM. Send passing work and evidence directly to QA only.
2. QA immediately sends PM `EXPORT-01.1 In review`. Quickly check only uncovered card UAT. For example, apply the filter and inspect the downloaded headers and matching rows if that workflow is still unverified. Send PM `EXPORT-01.1 Pass` or `EXPORT-01.1 Fail` with an approved evidence link in the same message immediately on completion, then send needed fixes directly to the responsible department. PM uses the link to update cards and release notes. QA sends nothing to the Coordinator. A correction returns through department smoke and a new scoped handoff.
3. Begin full regression only after slice completion. Verify builds only at milestone completion. If a required gate lacks evidence, hold delivery until it can be met. Only during full regression does QA run a gauntlet, routing failures to owners and checking affected coverage after fixes until passing or blocked. Never repeat verified testing, including department smoke. Reuse matching evidence across cards, builds and resumes. A changed input or mandatory fresh gate requires evidence for the new conditions only. Preserve clean-build requirements. One evidence owner records the revision, environment, commands, observations, acceptance decisions and gaps. A blocked check remains unverified.
4. Prepare the [pull request](Templates/Pull-Request.md) or equivalent review record and link the [evidence](Templates/Evidence.md). Assign one accountable reviewer to the exact target revision. If it changes, review the new head and rerun affected checks. QA may merge only with explicit owner opt-in (`qa_merge=on`), `github=on`, and all applicable review, merge, and release gates satisfied for the target. If the preference is off or absent, including on older installations, QA hands the merge back to the owner. Hold any blocked merge and record the unmet gate. Merge authority alone grants no release authority. Apply authorized tracker or review updates once and verify by reading back at the owning destination. Skip disabled integrations and use approved local records where applicable. Record the resulting revision and any remaining authorized work. Use a brief [retrospective](Templates/Retrospective.md) to inform the next owner-approved slice.

## Optional optimization

The top-level [optimization-coordinator](.agents/skills/optimization-coordinator/SKILL.md) stays dormant until the owner explicitly activates it for a scoped goal. It can then coordinate all departments directly under existing capacity and ownership limits.

Use bounded hill climbing. Set a baseline, metric, minimum improvement, correctness constraints, and time or trial limit. Change one variable at a time and compare under matching conditions. Keep a candidate only if it clears the threshold and preserves every constraint. Revert only the experimental change otherwise. Stop at the goal, a plateau, or the limit, whichever comes first. Report the best verified result and return to dormancy. Existing QA and release rules still apply.
