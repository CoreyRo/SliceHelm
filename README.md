# Software Delivery Kit

Created by Corey Rodems ([@CoreyRo](https://github.com/CoreyRo))

A small feature can scatter across requests, tracker cards, code reviews, and test logs. By the time it ships, it can be hard to tell what the owner approved, whether anyone tried the real workflow, or which build passed. This kit gives maintainers and small software teams a shared way to answer those questions with a few Markdown files.

Start with a vertical slice: one outcome a person can exercise through the normal interface. For **Export filtered orders as CSV** (**EXPORT-01**), apply a status filter, select Export CSV, and verify the download contains the matching rows. Record the requested behavior, who owns it, and the observed result. Empty exports and special characters can be added as scenarios when they are in scope. A visible first slice gives the team feedback while changes are still small. One focused check per card keeps coordination light, while integrated checks catch failures that appear when the full workflow comes together.

Try it with one already requested change. Fill in the [slice template](Templates/Slice.md), run the scenario, and record the result in the [evidence template](Templates/Evidence.md). A Markdown list works as the tracker. Adopt a dedicated board or automate checks when recurring upkeep justifies it.

- [Set up the kit](01-Setup.md) for a new or existing project.
- [Follow the delivery workflow](02-Delivery.md) with the complete CSV example.
- [Explore automation recipes](03-Automation.md) and their manual equivalents. The kit contains documentation only. Automation requires implementation and verification in your environment.

Picture your project notes as cards on a table. [GraphRAG](04-GraphRAG-and-MCP.md) draws lines between related cards, so a question about why an export leaves out certain orders can connect the request, decision, and test. Check the original notes because those links can be wrong. MCP gives an assistant a standard way to ask a separate search tool for those notes.

## Copyable templates

- [Project instructions](Templates/AGENTS.md) and [product brief](Templates/Product-Brief.md)
- [Slice and board cards](Templates/Slice.md)
- [Test and delivery evidence](Templates/Evidence.md)
- [Pull request](Templates/Pull-Request.md) and [retrospective](Templates/Retrospective.md)

## Operating skills

Each skill is a standalone instruction sheet. Open it directly or install it using your environment's documented skill discovery procedure.

| Skill | Use it for |
| --- | --- |
| [project-administration](Skills/project-administration/SKILL.md) | Record scope, authority, and status |
| [normal-work](Skills/normal-work/SKILL.md) | Organize routine delivery |
| [swarm](Skills/swarm/SKILL.md) | Coordinate explicitly authorized parallel work |
| [department-delegation](Skills/department-delegation/SKILL.md) | Assign work, ownership, and handoffs |
| [slice-operations](Skills/slice-operations/SKILL.md) | Plan and deliver an end-to-end user outcome |
| [project-knowledge](Skills/project-knowledge/SKILL.md) | Find and verify relevant project knowledge |
| [verification-evidence](Skills/verification-evidence/SKILL.md) | Connect acceptance to reproducible checks |
