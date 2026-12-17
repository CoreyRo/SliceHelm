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

## Card 1 onboarding

Follow the [SliceHelm installation guide](INSTALL.md) to bootstrap the current project or install the optional native Codex plugin. The bootstrap configures MCP in the destination project, and Codex loads that configuration after project trust.
Regenerate the packaged skills and templates with `python -B scripts/package_plugin.py` after editing their canonical copies. Check parity with `python -B scripts/package_plugin.py --check`.
