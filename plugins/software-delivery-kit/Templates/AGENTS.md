# Project instructions

Replace bracketed placeholders and remove this instruction after adapting the file.

## Project

- Purpose and scope · [relative path to the product brief]
- Source locations · [source, tests, configuration]
- Work tracker and evidence · [locations]
- Owner, review authority, and release authority · [roles or references]

## Authorization and work

- Track only work the owner explicitly requests. Record incidental findings in the handoff for an owner decision.
- Plan an end-to-end slice and its scenario cards before implementation. Confirm scope, acceptance, owner, and dependencies. Preserve uncommitted and unsaved work.
- Use a single owner for overlapping write scope. Delegate only within available authority and independent scope. Give each worker an acceptance check and a handoff target.
- Follow [review rules]. Merge, publish, or release only under [approval rules].

## Verification

| Operation | Verified project command or procedure |
| --- | --- |
| Install | [replace with project procedure] |
| Launch | [replace with project procedure] |
| Focused check | [replace with project procedure] |
| Full regression after slice completion | [replace with project procedure] |
| Milestone completion build | [replace with project procedure] |

- Read the complete scoped board at intake, scope changes and closure only. Between events retrieve changed cards and affected dependencies. Never rescan the backlog routinely.
- Reuse available workers where practical. Start with role-specific instructions, source excerpts and acceptance criteria. Fetch details on demand without inheriting whole chats. After assignment send only changed requirements, dependencies, blockers and decisions. Never resend the packet.
- Fingerprint relevant inputs, configuration, environment and coverage. Preserve matching evidence across unrelated commits. Recheck only invalidated coverage. Keep exact-revision review, approval and release gates separate.
- Use completion events instead of polling. PM reports only verified statuses and card IDs to Coordinator. Omit staffing and procedural boilerplate.
- Index only changed files. Exclude generated builds, QA artifacts, logs, caches, dependencies and temporary files. Retrieve targeted passages.
- Coordinator relays every new instruction to PM and waits for card IDs before assigning work. PM checks the backlog first, reuses coverage and creates only missing cards. Infer an existing epic and milestone independently. Leave uncertain links unset. PM never tests. Immediately send only IDs and statuses to Coordinator after intake and whenever PM work finishes.
- Departments immediately send PM "'`<ID> In progress`. Report non-testable completion directly to PM. For testable work, run the smoke gauntlet (check, fix, verify affected checks until passing or blocked). Hand passing work and evidence only to QA.
- QA immediately sends PM `<ID> In review`, then `<ID> Pass` or `<ID> Fail` with an evidence link for PM to update cards and release notes. QA sends nothing to Coordinator. Send fixes directly to the responsible department after reporting failure. Never repeat verified tests, including smoke checks. QA runs quick uncovered card UAT. Start full regression only after slice completion. Only full regression uses a QA loop. Verify builds only at milestone completion.

Store outcomes and gaps in [evidence location].
