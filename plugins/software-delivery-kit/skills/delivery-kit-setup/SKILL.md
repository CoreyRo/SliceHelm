---
name: delivery-kit-setup
description: Set up or reconfigure SliceHelm in the approved current project with the owner's tracker and integration choices.
---

# Set up SliceHelm

Paste this prompt into Codex with the intended project open.

```text
Set up SliceHelm in the current project. Identify the project root, read its README and project instructions, and use the absolute path to that approved root as the installer target. If the root is ambiguous, ask me to identify it.

Before running setup, ask me to choose all six preferences in one prompt and wait for my choices or approval of the defaults. Present these options together:
- Tracker: Markdown Kanban (default, markdown) or Linear (linear).
- GitHub project integration: off (default) or on.
- May QA merge eligible PRs after required checks pass? No (default) or Yes.
- Dashboard: off (default) or on.
- Local MCP: on (default) or off.
- Microsoft GraphRAG: isolated local setup (local), an approved existing backend (existing), or defer (default).

Make this chat the project's primary Coordinator and tell me to send subsequent project requests here. At setup and resume, ensure its title has exactly one leading ⭐, using mcp__codex_app__set_thread_title if supported and needed. Preserve the rest of the title and keep worker titles unchanged. If the title tool is unavailable or fails on the first attempt, give me the manual sidebar rename instructions and continue.

Create a unique temporary directory outside the target project and clone https://github.com/CoreyRo/SliceHelm.git into it. Verify the clone's Git root and confirm its origin is exactly https://github.com/CoreyRo/SliceHelm.git. Review the clone's install.py and INSTALL.md. From the clone, run python install.py "TARGET" --setup, replacing TARGET with the approved absolute project root. Use python install.py "TARGET" --setup --no-mcp if MCP is off. Keep installation changes in the approved project. Preserve existing guidance and settings, and report any setup conflict.

Use --qa-merge on only with GitHub on and an explicit Yes from the owner. Otherwise save --qa-merge off. Missing qa_merge means off. Never auto-merge without both github and qa_merge on. Preserve required reviews and release gates.

From the target root, save the actual six selected values. For the default choices, run:
python .delivery-kit/runtime/preferences.py --root "TARGET" --tracker markdown --github off --dashboard off --mcp on --graphrag defer --qa-merge off

This records six string selections in .delivery-kit/preferences.json. With the Markdown tracker, confirm that SLICEHELM-CARDS.md is present at the project root and use the markdown-kanban skill for tracker operations. With Linear, use the separately approved project. Verify the saved choices with:
python .delivery-kit/runtime/preferences.py --root "TARGET" --show

Confirm the installed runtime's doctor command reports initialized as true. When MCP is on, inspect the project's .codex/config.toml and confirm the SliceHelm MCP server launches the installed runtime with an explicit root pointing to this project. Tell me how to use Codex's project trust controls and open a fresh session so Codex can load that MCP server. When MCP is off, skip MCP configuration, probes, and calls.

Leave disabled integrations idle. With GitHub off, use local Git as needed and skip GitHub project actions, sync, and PRs. With dashboard off, skip dashboard generation and reporting. Use direct source search or local literal search when GraphRAG is deferred, pending, or blocked. A saved selection establishes my workflow preference. The explicit Yes authorizes eligible QA merges only. Get separate authorization for other remote project actions, provider setup, data disclosure, or possible cost. Leave credentials to me.

Relay each instruction to PM and wait for card IDs before assigning work.
PM checks the backlog first, creates only missing cards and infers existing
epic and milestone links independently, leaving unknown links unset.
PM never tests. PM immediately sends IDs and statuses to the Coordinator
after intake and when PM work finishes. Departments immediately send PM
the ID and In progress, then report non-testable completion directly to PM.
For testable work, loop smoke checks and fixes until passing or blocked.
Developers record focused checks before handoff only to QA.
QA immediately sends PM the ID and In review, then Pass or Fail with evidence for cards and release notes.
QA sends nothing to the Coordinator.
Send fixes directly to the responsible department. QA trusts matching developer results
and never repeats verified tests. Use quick uncovered card UAT only.
QA loops only during full regression after slice completion. Verify builds only at milestone completion.
- Read the complete scoped board at intake, scope changes and closure only. Between events retrieve changed cards and affected dependencies. Never rescan the backlog routinely.
- Reuse available workers where practical. Start with role-specific instructions, source excerpts and acceptance criteria. Fetch details on demand without inheriting whole chats. After assignment send only changed requirements, dependencies, blockers and decisions. Never resend the packet.
- Fingerprint relevant inputs, configuration, environment and coverage. Preserve matching evidence across unrelated commits. Recheck only invalidated coverage. Keep exact-revision review, approval and release gates separate.
- Use completion events instead of polling. PM reports only verified statuses and card IDs to Coordinator. Omit staffing and procedural boilerplate.
- Index only changed files. Exclude generated builds, QA artifacts, logs, caches, dependencies and temporary files. Retrieve targeted passages.

Accept scoped QA signoff without a second verification. Preserve all required gates and authorizations.

Keep the optional optimization-coordinator dormant until the project owner
explicitly activates it. Never launch it during setup or resume. Once activated,
it can coordinate all departments directly within the approved scope and budget.

For approved GraphRAG work, follow the project-knowledge skill. Confirm the allowlist, run a real index and smoke query against the approved corpus, and check the result against its sources. Report GraphRAG as verified only after both steps succeed.
```

## Resume or reconfigure

On resume, read `.delivery-kit/preferences.json` before using any integration. The `--show` command validates and displays it without writing. If an older setup lacks the profile, collect the six choices together before enabling optional actions.

On handoff or resume, trust recorded QA results for the same target, inputs, environment and coverage. Skip repeat verification of confirmed results. Check only missing or conflicting evidence and areas affected by relevant changes. Preserve mandatory fresh checks, reviews and release gates. Hold unmet gates without repeating verified coverage.

When the owner requests a preference change, read the existing selections and confirm the requested changes. Keep unspecified values. Switching GitHub off also sets qa_merge off. Re-enabling QA merges requires an explicit Yes. From the target root, run the preferences command again with `--reconfigure` and all six resulting values. Reread with `--show` and follow the resulting profile. Confirm any tracker migration separately and preserve the prior records. A preference update alone updates the profile and can create the Markdown board. Apply any authorized project-local integration configuration changes separately. In particular, skip MCP operations under the new profile when MCP is off, and verify explicitly approved project-local MCP configuration before using it when switched on.
