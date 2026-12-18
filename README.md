# SliceHelm

Created by Corey Rodems ([@CoreyRo](https://github.com/CoreyRo))

[Credits and acknowledgments](CREDITS.md)

A small feature can scatter across requests, tracker cards, code reviews, and test logs. By the time it ships, it can be hard to tell what the owner approved, whether anyone tried the real workflow, or which build passed. SliceHelm gives maintainers and small software teams a way to answer those questions with shared Markdown and a project-local command line. Try it on one requested change before deciding how much of the workflow to adopt.

## Token savings at a glance

**5,035 fewer context tokens** across six handoffs for a simulated login page, from planning through QA and closure.

| Login workflow comparison | Baseline tokens | Current SliceHelm | Tokens saved |
| --- | ---: | ---: | ---: |
| Previous SliceHelm | 11,672 | 6,637 | **5,035 (43.1%)** |
| Manual handoffs using today's instructions (estimated) | 8,573 | 6,637 | **1,936 (22.6%)** |

Both rows compare the same run against different baselines. Counts cover instructions and references only. The manual estimate assumes people carry earlier instructions forward. [See the stage breakdown and reproduce the benchmark](scripts/benchmark_login.py).

## Start with Codex

Open a chat for your intended project in Codex and paste this request. Keep that chat as your **⭐ Coordinator** and send new work requests there so project decisions and delivery evidence stay together.

```text
Act as my ⭐ Coordinator in this chat. Read INSTALL.md at https://github.com/CoreyRo/SliceHelm and ask for all six setup choices in one prompt. Then set up this project with my choices, preserve existing files, and verify setup.
```

Codex needs access to the public source and permission to write in the project. The Coordinator asks once before setup about your tracker, GitHub, QA merge consent, dashboard, MCP and graph search. The defaults use project-local Markdown cards in `SLICEHELM-CARDS.md` and local MCP, with GitHub and the dashboard off and graph search deferred. The local workflow uses Python 3.10 or newer and needs no GitHub or Linear account. The [installation guide](INSTALL.md) covers direct Python use and manual Markdown setup.

Start with a vertical slice: one outcome a person can exercise through the normal interface. For **Export filtered orders as CSV** (**EXPORT-01**), apply a status filter, select Export CSV, and verify the download contains the matching rows. Record the requested behavior, who owns it, and the observed result. Empty exports and special characters can be added as scenarios when they are in scope. A visible first slice gives the team feedback while changes are still small. Before assigning parallel work, confirm the host has available capacity and each worker has a ready task with its own write scope. One focused check per card keeps coordination light, while integrated checks catch failures that appear when the full workflow comes together.

Ask “May QA merge approved changes after all gates pass?” as the sixth grouped setup choice. Default to **No** (`qa_merge=off`). The CLI accepts `--qa-merge on` or `--qa-merge off`. Enabling it requires `github=on`.

Use [delivery procedures](02-Delivery.md) for intake, QA, review and handoff. QA merging defaults off. Release requires separate approval.

## Local context and recovery

SliceHelm keeps mandatory rules in AGENTS.md, loads procedures from skills when needed and keeps changing project state in local records. The [context compiler](CONTEXT.md) combines the kernel, triggered rules, ranked passages and scoped live work. Markdown stays authoritative. SQLite FTS5 handles ordinary retrieval without a server, model download or cloud account.

After full setup, try this request from your project root.

```sh
python -B .delivery-kit/runtime/kit.py context get-context --role qa --operation ready_for_review --task "Check the filtered CSV download"
```

Use the [runtime guide](RUNTIME.md) for feedback, active assignments, checkpoints, recovery and the read-only MCP interface. The [optional CPU vector path](VECTORS.md) and [GraphRAG](04-GraphRAG-and-MCP.md) are separate choices. Keep exact-revision review, verified evidence, owner approval and release authority distinct.

Try it with one already requested change. Fill in the [slice template](Templates/Slice.md), run the scenario, and record the result in the [evidence template](Templates/Evidence.md). Use [Markdown Kanban](.agents/skills/markdown-kanban/SKILL.md) to manage the local board. Adopt a dedicated board or automate checks when recurring upkeep justifies it.

- [Install the kit](INSTALL.md) with Codex or Python and verify the local setup.
- [Set up your project](01-Setup.md) and record its starting point.
- [Follow the delivery workflow](02-Delivery.md) with the complete CSV example.
- [Use the runtime](RUNTIME.md) for local cards, worker activity, and project status.
- [Explore automation recipes](03-Automation.md) and their manual equivalents.

## Half the context tokens, all required rules

SliceHelm supplied **277 tokens instead of 551** across four benchmark tasks. The biggest reduction came when resuming paused work. Finding the checkpoint took **37 tokens of context**, down from 133.

| Task | Manual estimate | SliceHelm measured | Tokens saved | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Resume paused work and find the checkpoint | 133 | 37 | 96 | **72.2%** |
| Review a failed export and route QA evidence | 141 | 57 | 84 | **59.6%** |
| Find earlier verification for a download | 141 | 82 | 59 | **41.8%** |
| Record duplicate feedback and keep its screenshot | 136 | 101 | 35 | **25.7%** |
| **All four tasks** | **551** | **277** | **274** | **49.7%** |

Both approaches retrieved **100% of required rules** and **100% of relevant documents** in this benchmark. Neither returned stale passages.

The manual estimate assumes a person includes every standing rule and the relevant procedure with each request. It models a workflow, not a population average. Both columns count the supplied passage text with `o200k_base`. They exclude prompts, tool output, responses and other session context.

### Example · Build a login page

> Create a responsive email and password form. Use the existing sign-in service, take users to the dashboard on success, and let them retry after an accessible error.

**6,637 context tokens across six handoffs**, down **43.1%** from the previous SliceHelm run. Planning saw the largest drop. Mentioning a network failure used to pull unrelated optimization instructions into the packet.

| Stage | Manual estimate today | Previous SliceHelm | Current SliceHelm |
| --- | ---: | ---: | ---: |
| Plan the page | 732 | 2,147 | 732 |
| Design the form | 955 | 897 | 794 |
| Connect sign-in | 970 | 1,023 | 683 |
| Run smoke checks | 1,716 | 2,385 | 1,317 |
| Verify acceptance | 1,734 | 2,491 | 1,423 |
| Close the slice | 2,466 | 2,729 | 1,688 |
| **Total context tokens** | **8,573** | **11,672** | **6,637** |

**With the same current instructions, SliceHelm saves 1,936 tokens (22.6%)** against a simulated manual handoff. The manual workflow carries forward every distinct passage needed so far. Shortening the procedures also cut that estimate from 13,496 to 8,573. This models one workflow. We have no population average for users.

Run [the benchmark](scripts/benchmark_login.py) with `python -B scripts/benchmark_login.py` using `tiktoken` and `o200k_base` to reproduce both current columns. It checks required passages and counts instruction and reference text only. The mock excludes code generation, tool output, chat history and billing. No login page was built or tested. See the [trial results](CONTEXT.md#login-workflow-trials).

### Smaller instructions before work starts

These are measured file sizes from the [previous SliceHelm revision](https://github.com/CoreyRo/SliceHelm/commit/8707fb399063f54fa15ffa7a68825ab9f9a495ca) and the current version. Setup runs separately, so these savings are excluded from the task totals above.

| Instruction file | Before | After | Tokens saved | Reduction |
| --- | ---: | ---: | ---: | ---: |
| [Permanent project rules](AGENTS.md) | 1,074 | 511 | 563 | **52.4%** |
| [Plugin setup instructions](plugins/software-delivery-kit/skills/delivery-kit-setup/SKILL.md) | 1,518 | 1,187 | 331 | **21.8%** |

[See the benchmark method, limitations and optional semantic search results](CONTEXT.md#measurements-from-the-workflow-upgrade).

## Update SliceHelm

In your **⭐ Coordinator** chat, say **“Update SliceHelm.”** The Coordinator should fetch the official repository and plugin updates even when the installed version appears current, preserve local edits, and verify the refreshed setup. See [the update procedure](INSTALL.md#update-slicehelm).

If the project does not yet have the `slicehelm-update` skill, bootstrap it in the Coordinator chat with this request:

```text
Fetch and read https://github.com/CoreyRo/SliceHelm/blob/main/.agents/skills/slicehelm-update/SKILL.md, then follow it to update SliceHelm in this project. Preserve local edits and verify the result.
```

SliceHelm Normal Work defaults to up to four concurrent subagents when delegation is authorized. Configure Codex for seven or more if you plan to use Swarm. An explicit Swarm uses all seven slots when seven independent tasks are ready and capacity permits. If the limit is unset, Codex chooses its own default. [Worker capacity](CAPACITY.md) · [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)

For upgrades, run `context sync` from the [installed entry point](CONTEXT.md#first-request) to refresh derived state. Preserve project-specific overrides, preferences and approved source lists.

## Try one slice

Open the CSV example packet, then use the [slice template](Templates/Slice.md) to plan an actual change you already requested. Describe what someone does through the normal interface, what they should observe, and where you will record the evidence.

## Copyable templates

- [Project instructions](Templates/AGENTS.md) and [product brief](Templates/Product-Brief.md)
- [Slice and board cards](Templates/Slice.md)
- [Test and delivery evidence](Templates/Evidence.md)
- [Pull request](Templates/Pull-Request.md) and [retrospective](Templates/Retrospective.md)

## Optional optimization

The top-level optimization coordinator stays dormant until the project owner explicitly activates it. It can then coordinate all departments directly for a [bounded hill climb](02-Delivery.md#optional-optimization) against a measurable goal.

## Operating skills

Open a skill directly as Markdown or select it in Codex from the project where it is available. See the official [Codex skills guide](https://developers.openai.com/codex/skills/) for discovery and invocation.

| Skill | Use it for |
| --- | --- |
| [project-administration](.agents/skills/project-administration/SKILL.md) | Record scope, authority, and status |
| [optimization-coordinator](.agents/skills/optimization-coordinator/SKILL.md) | Coordinate explicitly activated optimization across departments |
| [normal-work](.agents/skills/normal-work/SKILL.md) | Organize routine delivery |
| [swarm](.agents/skills/swarm/SKILL.md) | Coordinate explicitly authorized parallel work |
| [department-delegation](.agents/skills/department-delegation/SKILL.md) | Assign work, ownership, and handoffs |
| [slice-operations](.agents/skills/slice-operations/SKILL.md) | Plan and deliver an end-to-end user outcome |
| [project-knowledge](.agents/skills/project-knowledge/SKILL.md) | Find and verify relevant project knowledge |
| [verification-evidence](.agents/skills/verification-evidence/SKILL.md) | Connect acceptance to reproducible checks |
| [markdown-kanban](.agents/skills/markdown-kanban/SKILL.md) | Manage local delivery cards |
| `slicehelm-update` (see the [update procedure](INSTALL.md#update-slicehelm)) | Fetch and safely apply official SliceHelm updates |
| [context-efficiency](.agents/skills/context-efficiency/SKILL.md) | Retrieve the smallest useful context, minimize repeated worker context and coordinate efficiently while preserving correctness and safety. |
| [slice-planning](.agents/skills/slice-planning/SKILL.md) | Plan coherent milestones, vertical software slices, acceptance criteria, dependencies and sequenced implementation cards. |
| [feedback-intake](.agents/skills/feedback-intake/SKILL.md) | Capture ongoing owner feedback, references, corrections and retractions without confusing collection with authorization to implement. |
| [board-reconciliation](.agents/skills/board-reconciliation/SKILL.md) | Reconcile scoped tracker cards with actual ownership, dependencies, implementation, verification and release state. |
| [pause-resume](.agents/skills/pause-resume/SKILL.md) | Preserve compact durable checkpoints and safely reconcile interrupted or paused authorized delivery before resuming. |
| [dev-shutdown](.agents/skills/dev-shutdown/SKILL.md) | Safely shut down project development servers, build jobs, test runners, workers, applications, containers, VMs and services when authorized; preserve work and verify results. |
| [rule-audit](.agents/skills/rule-audit/SKILL.md) | Audit changes to a standing rule across canonical procedures and generated projects. |

### Optional project capabilities

Load only the skills relevant to an approved assignment. Adapt checks to the project's devices, standards and release constraints. Engine-specific development, lighting, animation and music remain separate.

| Skill | Use it for |
| --- | --- |
| [visual-qa](.agents/skills/visual-qa/SKILL.md) | Compare a rendered surface against an approved visual reference. |
| [ui-consistency](.agents/skills/ui-consistency/SKILL.md) | Design or check interface components against a project design system. |
| [accessibility](.agents/skills/accessibility/SKILL.md) | Evaluate accessibility of a changed user journey against its agreed standard. |
| [performance-budget](.agents/skills/performance-budget/SKILL.md) | Measure a change against an approved performance budget. |
| [build-delivery](.agents/skills/build-delivery/SKILL.md) | Prepare a milestone artifact and controlled handoff. |
| [installer-verification](.agents/skills/installer-verification/SKILL.md) | Check install, upgrade, repair and uninstall behavior in isolation. |
| [data-migration](.agents/skills/data-migration/SKILL.md) | Verify persistence and schema migration without risking user data. |
| [asset-provenance](.agents/skills/asset-provenance/SKILL.md) | Establish usage rights and traceability for assets in a deliverable. |
