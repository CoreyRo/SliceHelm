# SliceHelm

Created by Corey Rodems ([@CoreyRo](https://github.com/CoreyRo))

[Credits and acknowledgments](CREDITS.md)

A small feature can scatter across requests, tracker cards, code reviews, and test logs. By the time it ships, it can be hard to tell what the owner approved, whether anyone tried the real workflow, or which build passed. SliceHelm gives maintainers and small software teams a way to answer those questions with shared Markdown and a project-local command line. Try it on one requested change before deciding how much of the workflow to adopt.

## Start with Codex

Open a chat for your intended project in Codex and paste this request. Keep that chat as your **⭐ Coordinator** and send new work requests there so project decisions and delivery evidence stay together.

```text
Act as my ⭐ Coordinator in this chat. Read INSTALL.md at https://github.com/CoreyRo/SliceHelm and ask for all six setup choices in one prompt. Then set up this project with my choices, preserve existing files, and verify setup.
```

Codex needs access to the public source and permission to write in the project. The Coordinator asks once before setup about your tracker, GitHub, dashboard, MCP, and graph search. The defaults use project-local Markdown cards in `SLICEHELM-CARDS.md` and local MCP, with GitHub and the dashboard off and graph search deferred. The local workflow uses Python 3.10 or newer and needs no GitHub or Linear account. The [installation guide](INSTALL.md) covers direct Python use and manual Markdown setup.

Start with a vertical slice: one outcome a person can exercise through the normal interface. For **Export filtered orders as CSV** (**EXPORT-01**), apply a status filter, select Export CSV, and verify the download contains the matching rows. Record the requested behavior, who owns it, and the observed result. Empty exports and special characters can be added as scenarios when they are in scope. A visible first slice gives the team feedback while changes are still small. Before assigning parallel work, confirm the host has available capacity and each worker has a ready task with its own write scope. One focused check per card keeps coordination light, while integrated checks catch failures that appear when the full workflow comes together.

Ask “May QA merge approved changes after all gates pass?” as the sixth grouped setup choice. Default to **No** (`qa_merge=off`). The CLI accepts `--qa-merge on` or `--qa-merge off`. Enabling it requires `github=on`.

The Coordinator sends every instruction to Project Management (PM) and waits for cards. PM reuses existing cards, reports IDs and statuses, and never tests. Departments report starts and non-testable completion to PM. For testable work they run a smoke gauntlet and send passing work directly to QA.

QA reports review and a verdict with evidence to PM for cards and release notes, routes fixes to the owning department, and never repeats verified tests. QA covers only missing card UAT and loops only during full regression after slice completion. Verify builds only at milestone completion. See the [delivery workflow](02-Delivery.md#build-and-check).

QA may merge only with explicit owner opt-in (`qa_merge=on`), `github=on`, and all applicable review, merge, and release gates satisfied for the target. If the preference is off or absent, including on older installations, QA hands the merge back to the owner. Hold any blocked merge and record the unmet gate. Release needs separate authority. QA signoff is authoritative within its scope. The Coordinator accepts it without a second verification. Carry [verification evidence](.agents/skills/verification-evidence/SKILL.md) across handoffs, retries, and resumes. Reuse matching results without polling or rereading confirmed status. If the CSV fixture changes, rerun the checks that depend on it. Keep every required integration, review, and release gate. At handoff, review, or close, `slice-operations` loads the close reference and stops if the reference is unavailable or a required gate cannot be verified.

Try it with one already requested change. Fill in the [slice template](Templates/Slice.md), run the scenario, and record the result in the [evidence template](Templates/Evidence.md). Use [Markdown Kanban](.agents/skills/markdown-kanban/SKILL.md) to manage the local board. Adopt a dedicated board or automate checks when recurring upkeep justifies it.

- [Install the kit](INSTALL.md) with Codex or Python and verify the local setup.
- [Set up your project](01-Setup.md) and record its starting point.
- [Follow the delivery workflow](02-Delivery.md) with the complete CSV example.
- [Use the runtime](RUNTIME.md) for local cards, worker activity, and project status.
- [Explore automation recipes](03-Automation.md) and their manual equivalents.

## Update SliceHelm

In your **⭐ Coordinator** chat, say **“Update SliceHelm.”** The Coordinator should fetch the official repository and plugin updates even when the installed version appears current, preserve local edits, and verify the refreshed setup. See [the update procedure](INSTALL.md#update-slicehelm).

If the project does not yet have the `slicehelm-update` skill, bootstrap it in the Coordinator chat with this request:

```text
Fetch and read https://github.com/CoreyRo/SliceHelm/blob/main/.agents/skills/slicehelm-update/SKILL.md, then follow it to update SliceHelm in this project. Preserve local edits and verify the result.
```

SliceHelm Normal Work defaults to up to four concurrent subagents when delegation is authorized. Configure Codex for seven or more if you plan to use Swarm. An explicit Swarm uses all seven slots when seven independent tasks are ready and capacity permits. If the limit is unset, Codex chooses its own default. [Worker capacity](CAPACITY.md) · [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)

Picture your project notes as cards on a table. Microsoft GraphRAG draws lines between related cards, so a question about why an export leaves out certain orders can connect the request, decision, and test. Check the original notes because those links can be wrong. MCP gives an assistant a standard way to ask a separate tool to search your notes. During setup, your Coordinator will offer to set up graph search locally now, connect an approved existing backend, or defer. [Graph search and MCP guide](04-GraphRAG-and-MCP.md)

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
