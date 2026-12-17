---
name: delivery-kit-setup
description: Set up SliceHelm in the approved current project from a verified temporary clone of its public repository.
---

# Set up SliceHelm

Paste this prompt into Codex with the intended project open.

```text
Set up SliceHelm in the current project. Identify the project root, read its README and project instructions, and use the absolute path to that approved root as the installer target. If the root is ambiguous, ask me to identify it.

Create a unique temporary directory outside the target project and clone https://github.com/CoreyRo/SliceHelm.git into it. Verify the clone's Git root and confirm its origin is exactly https://github.com/CoreyRo/SliceHelm.git. Review the clone's install.py and INSTALL.md. From that clone, run python install.py with the approved project root as its positional target and --setup as the flag. Keep all installation changes in the approved project. Preserve existing guidance and settings, and report any setup conflict.

Confirm the installed runtime's doctor command reports initialized as true. Inspect the project's .codex/config.toml and confirm the SliceHelm MCP server launches the installed runtime with an explicit root pointing to this project. Tell me how to use Codex's project trust controls and open a fresh session so Codex can load that MCP server. Leave optional external connections for me to authorize.
```
