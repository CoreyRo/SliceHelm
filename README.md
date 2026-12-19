# TeamStaq · AI agent orchestration for OpenAI Codex

**One developer. An entire studio.**

TeamStaq coordinates AI coding agents across long-running software and game development projects. Use Codex to plan milestones, manage a Markdown or Linear Kanban board, divide work among developers, verify changes and prepare a release.

**[Get started in Codex](#start-with-codex) · [Compare workflow modes](#choose-how-much-of-the-workflow-to-hand-over) · [App development example](codex-software-development.md) · [Game development example](codex-game-development.md)**

## How TeamStaq coordinates a software project

Imagine you change how a game saves inventory. The new save loads, but can a player still craft an item after loading an older save? TeamStaq keeps that question attached to the work. The developer records what passed, QA checks the remaining risks, and you can see what still blocks release when you return in a new chat.

Solo developers can run the whole workflow from one Coordinator chat. Teams with an existing backlog and review process can hand off just the development work.

**Plan it. Build it. Test it. Ship it.**

| Stage | How TeamStaq helps |
| --- | --- |
| **Planning** | Break a product goal into milestones and features with clear acceptance criteria. |
| **Kanban** | Turn approved work into cards, track dependencies and keep statuses current in Markdown or Linear. |
| **Development** | Assign work to the right specialists, coordinate changes across systems and carry decisions forward between sessions. |
| **QA** | Track developer checks, verify remaining user scenarios and follow defects through fixes and regression testing. |
| **Release** | Connect milestone builds, review approvals and QA evidence to release notes so you can make the final decision to ship. |

**This is not for your simple login page!** Use plain chat for a one-off website, a small fix or a task you can finish in one conversation. TeamStaq’s planning, handoffs and QA tracking cost extra tokens.

## Choose how much of the workflow to hand over

**Full Studio** is the default. Give TeamStaq a product goal and it coordinates planning, Kanban, development, QA and release preparation. Choose it when you want one place to see what’s planned, what’s been verified and what still needs your approval.

**Orchestrator** is for teams with their own backlog, QA process and pull requests. Give TeamStaq a ready task, acceptance criteria and any constraints. It coordinates developers, runs focused smoke checks and returns changes, evidence and gaps to you. You skip the extra planning and release handoffs.

**Custom** lets you pick responsibilities individually. For example, keep planning, Kanban and releases in your existing tools while TeamStaq coordinates development and independent QA.

| Capability | Standard Codex | Full Studio | Orchestrator | Custom |
| --- | :---: | :---: | :---: | :---: |
| Write code, run tests and review changes on request | ✅ | ✅ | ✅ | ✅ |
| Draft a plan or task list on request | ✅ | ✅ | ✅ | ✅ |
| Delegate parallel work on supported hosts | ✅ | ✅ | ✅ | ✅ |
| Manage milestones and break goals into slices | | ✅ | | Optional |
| Assign a project manager to coordinate status | | ✅ | | Optional |
| Maintain a Markdown or Linear Kanban board | | ✅ | | Optional |
| Coordinate specialized departments and track ownership | | ✅ | ✅ | Optional |
| Reuse workers and send only changes on follow-up | | ✅ | ✅ | Optional |
| Require developer smoke checks before handoff | | ✅ | ✅ | Optional |
| Route remaining checks to independent QA | | ✅ | | Optional |
| Coordinate regression after slice completion | | ✅ | | Optional |
| Prepare milestone builds, PRs and release notes | | ✅ | | Optional |
| Maintain an indexed project knowledge base | | ✅ | ✅ | Optional |
| Select instructions by role and task | | ✅ | ✅ | Optional |

A checkmark means included. A blank means you manage that step yourself. The first three rows describe [Codex capabilities](https://developers.openai.com/codex/cli/features/). The remaining rows describe the ongoing TeamStaq workflow. Standard Codex here assumes no added project workflow. Available tools and permissions still apply.

**Try it in the Coordinator chat**

- **Full Studio** — “Plan the inventory overhaul, create cards and coordinate it through QA and release preparation.”
- **Orchestrator** — “Implement the attached inventory task, run focused checks and send me the diff and evidence. I’ll handle the PR.”
- **Custom** — “Keep my board and release process. Coordinate developers and QA, and use project knowledge and targeted context.”

[Set or change your mode](INSTALL.md#workflow-modes). The mode controls responsibilities. Normal Work and Swarm control staffing. Enabling a feature never grants permission to merge, publish or deploy.

Created by Corey Rodems ([@CoreyRo](https://github.com/CoreyRo)) · [Credits and acknowledgments](CREDITS.md)

## Projected token use on long-running projects

| Project scope | Astra alone | With TeamStaq | Projected savings |
| --- | ---: | ---: | ---: |
| Mature application, 100 tasks | 5,200,000 | 3,730,000 | **1,470,000 (28.3%)** |
| Large game, 250 tasks | 19,200,000 | 12,025,000 | **7,175,000 (37.4%)** |

<sub><strong>Illustrative Full Studio estimates only.</strong> Both scenarios budget the same number of tokens for writing code. The projected savings depend on how often the team avoids repeated explanations, rework and duplicate verification. Actual savings could be smaller or zero.</sub>

[See the assumptions and detailed tables](#project-cost-assumptions) · [See measured retrieval results](#measured-context-retrieval)

## Start with Codex

Open a chat for your intended project in Codex and paste this request. Keep that chat as your **⭐ Coordinator** and send new work requests there so project decisions and delivery evidence stay together.

```text
Act as my ⭐ Coordinator in this chat. Read https://github.com/CoreyRo/TeamStaq/blob/main/INSTALL.md and ask for the workflow mode, any Custom features and six setup choices in one prompt. Then set up this project with my choices, preserve existing files, and verify setup.
```

Codex needs access to the public source and permission to write in the project. The Coordinator asks once before setup about your workflow mode, tracker, GitHub, QA merge consent, dashboard, MCP and graph search. The defaults use project-local Markdown cards in `TEAMSTAQ-CARDS.md` and local MCP, with GitHub and the dashboard off and graph search deferred. The local workflow uses Python 3.10 or newer and needs no GitHub or Linear account. The [installation guide](INSTALL.md) covers direct Python use and manual Markdown setup.

Follow a worked example for [Kanban and QA on a web application](codex-software-development.md) or [coordinating Unity developers on a game](codex-game-development.md).

Ask “May QA merge approved changes after all gates pass?” alongside the other preferences. Default to **No** (`qa_merge=off`). The CLI accepts `--qa-merge on` or `--qa-merge off`. Enabling it requires managed QA and release plus `github=on`.

Use [delivery procedures](02-Delivery.md) for intake, QA, review and handoff. QA merging defaults off. Release requires separate approval.

## Local context and recovery

**Bringing an existing project?** TeamStaq keeps your instructions and checks for conflicting settings. [Review the rules and recovery commands](INSTALL.md#existing-project-instructions) before handing off work.

Returning workers can reuse verified instructions and receive only changed board rows. Full Studio can shorten selected handoffs when the managed rules match and the card passes preflight. [Delivery options and recovery](CONTEXT.md#delivery-options) explain when full instructions return.

TeamStaq keeps mandatory rules in AGENTS.md, loads procedures from skills when needed and keeps changing project state in local records. The [context compiler](CONTEXT.md) combines the kernel, triggered rules, ranked passages and scoped live work. Markdown stays authoritative. SQLite FTS5 handles ordinary retrieval without a server, model download or cloud account.

For Orchestrator, see the [owner-ready task walkthrough](RUNTIME.md#owner-ready-tasks). For Full Studio, try this request from your project root.

```sh
python -B .delivery-kit/runtime/kit.py context get-context --role qa --operation ready_for_review --task "Check the filtered CSV download"
```

Use the [runtime guide](RUNTIME.md) for feedback, active assignments, checkpoints, recovery and the read-only MCP interface. The [optional CPU vector path](VECTORS.md) and [GraphRAG](04-GraphRAG-and-MCP.md) are separate choices. Keep exact-revision review, verified evidence, owner approval and release authority distinct.

In Full Studio, try it with one already requested change. Fill in the [slice template](Templates/Slice.md), run the scenario, and record the result in the [evidence template](Templates/Evidence.md). Use [Markdown Kanban](.agents/skills/markdown-kanban/SKILL.md) to manage the local board. Adopt a dedicated board or automate checks when recurring upkeep justifies it.

- [Install the kit](INSTALL.md) with Codex or Python and verify the local setup.
- [Set up your project](01-Setup.md) and record its starting point.
- [Follow the delivery workflow](02-Delivery.md) with the complete CSV example.
- [Use the runtime](RUNTIME.md) for local cards, worker activity, and project status.
- [Explore automation recipes](03-Automation.md) and their manual equivalents.

## Frequently asked questions

### Can I use TeamStaq with my existing Kanban board?

Yes. Full Studio supports project-local Markdown cards or an approved Linear project. If your team already manages its own backlog elsewhere, choose Orchestrator and supply a ready task. You keep the board and PR workflow.

### Can I coordinate multiple Codex agents without giving them merge access?

Yes. Assign separate work to developers and keep QA merging off. Parallel work depends on your host’s capacity. [Normal Work and Swarm](CAPACITY.md) set staffing limits independently of workflow mode.

### How does TeamStaq remember project decisions between Codex sessions?

TeamStaq saves project records and checkpoints locally. The [context compiler](CONTEXT.md) looks up relevant instructions, dependencies and evidence for the current role. A new session can resume from those records. Explicit holds stay in force.

### Do I need an MCP server or a vector database?

No. You can use the local Python CLI and SQLite text search with MCP off. [Vector search](VECTORS.md) and [Microsoft GraphRAG](04-GraphRAG-and-MCP.md) are optional.

### Does TeamStaq reduce Codex token usage?

It can reduce repeated context when a project spans many sessions. Coordination also uses tokens. Compare the [measured retrieval example](#measured-context-retrieval) with the [assumptions behind the project estimates](#project-cost-assumptions) before budgeting.

## Project cost assumptions

These scenarios compare a user managing development through ordinary Astra chats with a team using TeamStaq Full Studio for the same scope. The plain-chat user manages tasks and QA through conversation, without a separate project memory, retrieval system or workflow kit.

Each row is an assumed token budget across the entire project. Count each activity once. For example, the QA row covers planned checks, while the duplicate row covers unnecessary repeats. The model budgets 5,100 extra instruction tokens per task for TeamStaq. It counts text exchanged about tests and builds, excluding machine time and infrastructure costs.

### Mature application · 100 tasks

An existing web and mobile application spans authentication, messaging, notifications, payments and administration. Several milestones require changes across clients and shared services.

| Token use | Astra alone | With TeamStaq |
| --- | ---: | ---: |
| Planning and backlog management | 180,000 | 110,000 |
| Project context retrieval | 650,000 | 220,000 |
| Implementation | 2,000,000 | 2,000,000 |
| Workflow instructions | 0 | 510,000 |
| Repeated explanations | 350,000 | 70,000 |
| Forgotten requirements and rework | 480,000 | 180,000 |
| QA and regression testing | 650,000 | 390,000 |
| Duplicate verification | 280,000 | 40,000 |
| Cross-session recovery | 420,000 | 90,000 |
| Documentation and release management | 190,000 | 120,000 |
| **Projected total** | 5,200,000 | 3,730,000 |

### Large game · 250 tasks

A Unity team develops combat, inventory, crafting, AI, progression, saves, UI and audio across multiple releases. The model assumes the team can reuse earlier decisions and verification evidence when the relevant inputs stay unchanged.

| Token use | Astra alone | With TeamStaq |
| --- | ---: | ---: |
| Architecture and planning | 600,000 | 350,000 |
| Codebase and project knowledge | 2,800,000 | 850,000 |
| Gameplay implementation | 6,000,000 | 6,000,000 |
| Workflow instructions | 0 | 1,275,000 |
| Repeated context and explanations | 1,800,000 | 300,000 |
| Cross-system integration fixes | 1,500,000 | 850,000 |
| Forgotten decisions and rework | 1,200,000 | 350,000 |
| QA and regression testing | 2,400,000 | 1,400,000 |
| Duplicate testing and builds | 1,100,000 | 150,000 |
| Session recovery and handoffs | 1,400,000 | 250,000 |
| Documentation and release management | 400,000 | 250,000 |
| **Projected total** | 19,200,000 | 12,025,000 |

### Accuracy, follow-up prompts and continuity

The ranges below illustrate assumptions about team behavior. They are unvalidated and are not inputs to a second round of savings calculations. First-pass coverage means the share of acceptance criteria met before a user asks for corrections.

| Planning assumption | Astra alone | With TeamStaq |
| --- | ---: | ---: |
| First-pass requirement coverage | 65–85% | 85–95% |
| Corrective prompts per 100 tasks | 150–300 | 50–120 |
| Forgotten decisions per 100 tasks | 10–25 | 2–8 |
| Share of verification repeated unnecessarily | 20–40% | 3–10% |
| Tokens to resume after an interruption | 3,000–15,000 | 500–3,000 |
| Task tracking | User maintains the list | Linked project cards |
| Verification history | User finds earlier results | Evidence linked to tested inputs |
| Cross-session continuity | User reconstructs context | Saved checkpoints and project records |

### Illustrative savings by project scale

These rough planning ranges describe possible scenarios, not measured averages or confidence intervals. A team that already maintains excellent records may have little repeated work to eliminate.

| Project type | Assumed token savings |
| --- | ---: |
| Established application | 15–30% |
| Mature multi-platform application | 20–35% |
| Large interconnected game | 25–40% |
| Long-running multi-department project | 25–45% |

### When does the extra work pay off?

At 5,100 instruction tokens per task, the workflow needs to prevent more than 5,100 tokens of other work per task on average to save tokens overall. For example, if a team avoids only 3,000 tokens of repetition per task, it spends 2,100 more per task. Compare your own project history before budgeting around these estimates.

## Measured context retrieval

The following small benchmark measures retrieved text only. It does not validate the project-wide projections above.

TeamStaq supplied **277 tokens instead of 551** across four benchmark tasks. The biggest reduction came when resuming paused work. Finding the checkpoint took **37 tokens of context**, down from 133.

| Task | Manual estimate | TeamStaq measured | Tokens saved | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Resume paused work and find the checkpoint | 133 | 37 | 96 | **72.2%** |
| Review a failed export and route QA evidence | 141 | 57 | 84 | **59.6%** |
| Find earlier verification for a download | 141 | 82 | 59 | **41.8%** |
| Record duplicate feedback and keep its screenshot | 136 | 101 | 35 | **25.7%** |
| **All four tasks** | **551** | **277** | **274** | **49.7%** |

Both approaches retrieved **100% of required rules** and **100% of relevant documents** in this benchmark. Neither returned stale passages.

The manual estimate assumes a person includes every standing rule and the relevant procedure with each request. It models a workflow, not a population average. Both columns count the supplied passage text with `o200k_base`. They exclude prompts, tool output, responses and other session context.

[See the benchmark method, limitations and optional semantic search results](CONTEXT.md#measurements-from-the-workflow-upgrade).

## Update TeamStaq

In your **⭐ Coordinator** chat, say **“Update TeamStaq.”** The Coordinator should fetch the official repository and plugin updates even when the installed version appears current, preserve local edits, and verify the refreshed setup. See [the update procedure](INSTALL.md#update-teamstaq).

If the project does not yet have the `teamstaq-update` skill, bootstrap it in the Coordinator chat with this request:

```text
Fetch and read https://github.com/CoreyRo/TeamStaq/blob/main/.agents/skills/teamstaq-update/SKILL.md, then follow it to update TeamStaq in this project. Preserve local edits and verify the result.
```

TeamStaq Normal Work defaults to up to four concurrent subagents when delegation is authorized. Configure Codex for seven or more if you plan to use Swarm. An explicit Swarm uses all seven slots when seven independent tasks are ready and capacity permits. If the limit is unset, Codex chooses its own default. [Worker capacity](CAPACITY.md) · [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)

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
| `teamstaq-update` (see the [update procedure](INSTALL.md#update-teamstaq)) | Fetch and safely apply official TeamStaq updates |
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
