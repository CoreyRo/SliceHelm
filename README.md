# SliceHelm

Created by Corey Rodems ([@CoreyRo](https://github.com/CoreyRo))

[Credits and acknowledgments](CREDITS.md)

A small feature can scatter across requests, tracker cards, code reviews, and test logs. By the time it ships, it can be hard to tell what the owner approved, whether anyone tried the real workflow, or which build passed. SliceHelm gives maintainers and small software teams a way to answer those questions with shared Markdown and a project-local command line. Try it on one requested change before deciding how much of the workflow to adopt.

## Start with Codex

Open your intended project in Codex and paste this request.

```text
Set up SliceHelm only in the project I have open. Find the actual project root and read its instructions. Make a temporary clone of https://github.com/CoreyRo/SliceHelm, review INSTALL.md and install.py, and run python install.py "TARGET" --setup from the clone with TARGET replaced by the actual project root. Preserve the target project's files and existing configuration. Check that doctor reports a healthy initialized runtime. Stop and report any conflict, and report the files and configuration added. Leave external integrations disconnected. Help me plan only one change I have already requested.
```

Codex needs access to the public source and permission to write in the project. The local workflow uses Python 3.10 or newer and needs no GitHub or Linear account. The [installation guide](INSTALL.md) covers direct Python use and manual Markdown setup.

Start with a vertical slice: one outcome a person can exercise through the normal interface. For **Export filtered orders as CSV** (**EXPORT-01**), apply a status filter, select Export CSV, and verify the download contains the matching rows. Record the requested behavior, who owns it, and the observed result. Empty exports and special characters can be added as scenarios when they are in scope. A visible first slice gives the team feedback while changes are still small. One focused check per card keeps coordination light, while integrated checks catch failures that appear when the full workflow comes together.

Try it with one already requested change. Fill in the [slice template](Templates/Slice.md), run the scenario, and record the result in the [evidence template](Templates/Evidence.md). A Markdown list works as the tracker. Adopt a dedicated board or automate checks when recurring upkeep justifies it.

- [Install the kit](INSTALL.md) with Codex or Python and verify the local setup.
- [Set up your project](01-Setup.md) and record its starting point.
- [Follow the delivery workflow](02-Delivery.md) with the complete CSV example.
- [Use the runtime](RUNTIME.md) for local cards, worker activity, and project status.
- [Explore automation recipes](03-Automation.md) and their manual equivalents.

Picture your project notes as cards on a table. [Microsoft GraphRAG](04-GraphRAG-and-MCP.md) draws lines between related cards, so a question about why an export leaves out certain orders can connect the request, decision, and test. Check the original notes because those links can be wrong. MCP gives an assistant a standard way to ask a separate tool to search your notes.

## Try one slice

Open the CSV example packet, then use the [slice template](Templates/Slice.md) to plan an actual change you already requested. Describe what someone does through the normal interface, what they should observe, and where you will record the evidence.

## Copyable templates

- [Project instructions](Templates/AGENTS.md) and [product brief](Templates/Product-Brief.md)
- [Slice and board cards](Templates/Slice.md)
- [Test and delivery evidence](Templates/Evidence.md)
- [Pull request](Templates/Pull-Request.md) and [retrospective](Templates/Retrospective.md)

## Operating skills

Open a skill directly as Markdown or select it in Codex from the project where it is available. See the official [Codex skills guide](https://developers.openai.com/codex/skills/) for discovery and invocation.

| Skill | Use it for |
| --- | --- |
| [project-administration](.agents/skills/project-administration/SKILL.md) | Record scope, authority, and status |
| [normal-work](.agents/skills/normal-work/SKILL.md) | Organize routine delivery |
| [swarm](.agents/skills/swarm/SKILL.md) | Coordinate explicitly authorized parallel work |
| [department-delegation](.agents/skills/department-delegation/SKILL.md) | Assign work, ownership, and handoffs |
| [slice-operations](.agents/skills/slice-operations/SKILL.md) | Plan and deliver an end-to-end user outcome |
| [project-knowledge](.agents/skills/project-knowledge/SKILL.md) | Find and verify relevant project knowledge |
| [verification-evidence](.agents/skills/verification-evidence/SKILL.md) | Connect acceptance to reproducible checks |
