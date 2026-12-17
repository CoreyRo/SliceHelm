# AGENTS.md

## Coordinator chat

During SliceHelm setup, establish the current chat as the project's primary Coordinator and tell the project owner to return to it for subsequent project requests. At initialization and resume, ensure the primary Coordinator title has exactly one leading ⭐. Follow the [project administration skill](.agents/skills/project-administration/SKILL.md) for supported title handling and the [project knowledge skill](.agents/skills/project-knowledge/SKILL.md) for the selected GraphRAG route.

## Project preferences

Before setup, collect the five choices in one prompt and save them using the [setup skill](plugins/software-delivery-kit/skills/delivery-kit-setup/SKILL.md). On resume, read `.delivery-kit/preferences.json` before using an integration. Use the setup skill's reconfiguration instructions when the owner asks to change choices.

Use [Markdown Kanban](.agents/skills/markdown-kanban/SKILL.md) with the root `SLICEHELM-CARDS.md` for `tracker=markdown`, or the approved Linear project for `tracker=linear`. Skip GitHub project actions and PR handling when `github=off`. Local Git still works. Skip dashboard generation and reporting when `dashboard=off` and MCP configuration and calls when `mcp=off`. With `graphrag=defer`, use direct or local literal search. Obtain separate authorization before remote project actions, provider setup, data disclosure, or cost. Leave credentials to the owner.

## Project workflow

- Read the project's README and any instructions for the files you will touch. Keep this kit's defaults subordinate to established project rules and the user's authorized scope.
- Start with one end-to-end user outcome. Identify the normal entry point, the expected result, known exclusions, and an observable acceptance check. Follow the selected tracker and its ownership, approval, and status conventions.
- Keep work small and preserve existing changes. Assign independent work only when approved, with clear ownership and dependencies. SliceHelm Normal Work allows up to four active subagents per chat. Explicit Swarm may use all seven when useful at the recommended capacity, or a higher configured limit. Codex host defaults can vary. Always apply stricter user or host limits. Before launch, verify usable capacity, independently ready scope, prerequisites, and exclusive ownership. Follow the [department delegation skill](.agents/skills/department-delegation/SKILL.md) for worker reuse and handoffs.
- Use a two-stage gauntlet. Developers record focused checks before handoff. QA trusts matching developer results and runs the integrated workflow, applicable regression, and build validation once per candidate. Retry only affected checks and mandatory gates. Assign one owner for the integrated evidence record and record the revision, commands, results, and any missing evidence.
- QA signoff is authoritative within its scope. The Coordinator accepts it without a second verification. Across retries, handoffs, and resumes, reuse [recorded evidence](.agents/skills/verification-evidence/SKILL.md) when the target, inputs, environment, and required coverage match. Do not poll or reread confirmed status. Verify only missing, conflicting, or affected results. Honor mandatory fresh checks and all review and release gates.
- QA owns merge only when existing standing authorization covers the target and all required review, merge, and release gates pass. Otherwise record the unmet condition and hold the merge. Release requires its own authority.
- The optional top-level [optimization-coordinator](.agents/skills/optimization-coordinator/SKILL.md) stays dormant until the owner explicitly activates it. It may then coordinate all departments directly within the approved scope and budget. Follow the [bounded hill-climbing procedure](02-Delivery.md#optional-optimization).
- Follow the project's review, merge, and release controls. Treat an authorization for one step as limited to that step. Designate one accountable reviewer for the exact target revision and renew review if it changes. Apply authorized connector changes once and verify by reading back, using the [project administration skill](.agents/skills/project-administration/SKILL.md).
- When editing this kit, preserve generic examples and attribution, check relative links and skill frontmatter, and run `python -B -m unittest discover -s tests -v` when changing the installer.
