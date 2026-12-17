# Software Delivery Kit

Created by Corey Rodems ([@CoreyRo](https://github.com/CoreyRo))

A small feature can scatter across requests, tracker cards, code reviews, and test logs. By the time it ships, it can be hard to tell what the owner approved, whether anyone tried the real workflow, or which build passed. This kit gives maintainers and small software teams a shared way to answer those questions with a few Markdown files.

Start with a vertical slice: one outcome a person can exercise through the normal interface. For **Export filtered orders as CSV** (**EXPORT-01**), apply a status filter, select Export CSV, and verify the download contains the matching rows. Record the requested behavior, who owns it, and the observed result. Empty exports and special characters can be added as scenarios when they are in scope. A visible first slice gives the team feedback while changes are still small. One focused check per card keeps coordination light, while integrated checks catch failures that appear when the full workflow comes together.

Try it with one already requested change. Fill in the [slice template](Templates/Slice.md), run the scenario, and record the result in the [evidence template](Templates/Evidence.md). A Markdown list works as the tracker. Adopt a dedicated board or automate checks when recurring upkeep justifies it.

- [Set up the kit](01-Setup.md) for a new or existing project.
- [Follow the delivery workflow](02-Delivery.md) with the complete CSV example.
- [Explore automation recipes](03-Automation.md) and their manual equivalents. Delivery automation requires implementation and verification in your environment.

Picture your project notes as cards on a table. [GraphRAG](04-GraphRAG-and-MCP.md) draws lines between related cards, so a question about why an export leaves out certain orders can connect the request, decision, and test. Check the original notes because those links can be wrong. MCP gives an assistant a standard way to ask a separate search tool for those notes.

## Start with Codex

### Add the kit to an existing project

Open your project in Codex and paste this prompt:

```text
Use https://github.com/CoreyRo/software-delivery-kit to set up a lightweight delivery workflow in this project. Read its README and INSTALL.md, then read this project's instructions. Preserve existing files and project rules. Preview the project-local install and tell me what it would add or conflict with before writing. Once I approve the preview, install what fits and help me define one vertical slice for a change I've requested.
```

Codex needs access to the public repository and permission to write in your project. Follow [INSTALL.md](INSTALL.md) for a local clone, an installer preview, or a manual Markdown setup.

### Start with a fresh repository

```sh
git clone https://github.com/CoreyRo/software-delivery-kit.git
cd software-delivery-kit
```

Open that folder in Codex and use it as a starting point. The root [AGENTS.md](AGENTS.md) gives Codex a delivery workflow, and the seven skills are already in the repository's `.agents/skills/` directory. Review the files before trusting the repository. Open a fresh session after setup if the instructions or skills have not loaded. If you want the kit in a separate new product repository, use [the project-local install](INSTALL.md) with that repository as the target.

### Try one slice

For a walkthrough, ask Codex: “Use the slice-operations skill and the CSV export example to draft a slice plan. Include the real user workflow, the checks that would demonstrate acceptance, and the evidence to record. Keep this to planning.” For actual work, substitute a change you have already requested and use the same approach.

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
