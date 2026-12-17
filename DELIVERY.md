# KIT-01 — One-action onboarding

A team member can paste one request into Codex or run one project-local bootstrap command, then manage and verify a delivery slice in that project.

| Card | Scope and acceptance |
| --- | --- |
| KIT-01.1 | Install and plugin. An isolated Codex profile can install the marketplace plugin, and bootstrap can seed a project safely without a manual clone. |
| KIT-01.2 | Runtime and task management. Initialize a project and persist the full lifecycle of a local task. |
| KIT-01.3 | Knowledge and GraphRAG. Query permitted project evidence and verify index scope. |
| KIT-01.4 | Dashboard. Display the initialized project's tasks and evidence. |
| KIT-01.5 | GitHub and Linear. Connect explicitly approved targets and verify scoped integration behavior. |
| KIT-01.6 | Docs, licenses, and end-to-end acceptance. Document installation and permissions, review licensing, and exercise the complete workflow from a fresh checkout. |
| KIT-01.7 | Coordinator onboarding. A successful setup guides Codex to prefix the Coordinator chat title with a star and continue the handoff in the same chat. Shell users can paste the handoff. |
| KIT-01.8 | GraphRAG setup prompt. The Coordinator explicitly asks whether to set up Microsoft GraphRAG, reviews the docs and a local provider option before execution, and records `deferred` or `verified` according to the outcome. |
| KIT-01.9 | Integrated onboarding verification. Exercise setup from a clean target, check the handoff and consent boundary, and verify preview and basic install still work. |
| KIT-01.10 | Capacity guidance. Document how to measure available capacity and choose worker limits for Normal Work and Swarm. Verify both skills point to the guidance and packaged copies match the canonical skills. |
| KIT-01.11 | Update skill. Install and package `slicehelm-update`. Verify the packaged instructions match the canonical skill, preview changes to a previously installed project, and apply an approved update while preserving local edits and runtime state. |
| KIT-01.12 | Setup preferences. Collect the five choices together, save them locally, use them when resuming, and support reconfiguration. Exercise MCP opt-out and the Markdown and Linear tracker choices without contacting a remote service. |
| KIT-01.13 | Markdown tracker skill. Install and package `markdown-kanban`. Verify the packaged instructions match the canonical skill and guide users through maintaining the board in `SLICEHELM-CARDS.md`. |

## Card 1 onboarding

Follow the [SliceHelm installation guide](INSTALL.md) to bootstrap the current project or install the optional native Codex plugin. The bootstrap configures MCP in the destination project, and Codex loads that configuration after project trust.
Regenerate the packaged skills and templates with `python -B scripts/package_plugin.py` after editing their canonical copies. Check parity with `python -B scripts/package_plugin.py --check`.
