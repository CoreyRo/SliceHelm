# Install SliceHelm

Use the [one-paste Codex request](README.md#start-with-codex) from the root of the project you want to set up, or follow the Python steps below. The project directory must already exist. Core setup uses Python 3.10 or newer and public repository access. It requires no external tracker or model-provider account.

For the one-paste flow, the Coordinator identifies the open project's root and reads its instructions, makes a temporary clone of the public SliceHelm repository, reviews `install.py`, asks for the choices below in one prompt, and runs the Python setup command against the actual target. Preserve existing files and configuration, report any setup conflict before proceeding, and summarize added files and configuration with the `doctor` result.

## Establish the Coordinator chat

Use one Codex chat in the project as the **⭐ Coordinator**. Send new work requests there so the Coordinator can capture scope, agree on acceptance evidence, and track delivery under your project's rules.

At initialization and resume, follow the [project administration skill](.agents/skills/project-administration/SKILL.md) to ensure exactly one leading ⭐ on the primary Coordinator chat's title. Keep worker titles unchanged. If the supported title update is unavailable, follow the skill's manual alternative.

## Choose project knowledge setup

Before running setup, the Coordinator asks for all six choices in one prompt and waits for your reply. You can accept the defaults or override individual choices.

| Setting | Choices | Default |
| --- | --- | --- |
| Tracker | `markdown` (project-local cards) or `linear` | `markdown` |
| GitHub integration | `on` or `off` | `off` |
| Local dashboard | `on` or `off` | `off` |
| Local search via MCP | `on` or `off` | `on` |
| Microsoft GraphRAG | `local`, `existing`, or `defer` | `defer` |
| Allow QA to squash-merge approved slice PRs? | Yes (`on`) or No (`off`) | No (`off`) |

Set `qa_merge` to `on` with `--qa-merge on` only after you explicitly answer Yes and enable GitHub. QA must verify the reviewed head, sign off, satisfy required checks and repository protections, and honor any holds or personal approval requirements before merging. Older projects without `qa_merge` default to `off`.

For example, reply “Use the defaults, but turn MCP off.” Choosing an integration records intent. Remote access requires separate authorization for the account and scope. Installation does not authorize costs or credentials. The Coordinator skips disabled integrations and offers the dashboard only when enabled.

- **`local`** sets up graph search on your machine. Review and approve a file allowlist, then configure compatible private local chat and embedding endpoints. Validate the approved index and run a test query. [Guided local setup](KNOWLEDGE.md#guided-local-graphrag-setup)
- **`existing`** uses an approved backend. Confirm its operator, exact project and corpus, authorized access, and where the queries and documents will go. Use its supported client to verify a scoped test query against an approved source. [Existing backend validation](KNOWLEDGE.md#connect-an-approved-existing-backend)
- **`defer`** skips graph setup. The standard [SQLite context subsystem](CONTEXT.md), local literal search for explicitly indexed files and read-only MCP tools (when enabled) work without GraphRAG.

## Run the Python installer

Get a local clone of the public repository outside the project you are setting up and review its installer. Replace `TARGET` with the path to the existing project directory.

```sh
git clone https://github.com/CoreyRo/SliceHelm.git
cd SliceHelm
python install.py "TARGET" --setup
```

The setup command installs runtime files, templates, project instructions, and the [core and optional skills](README.md#operating-skills). The optional `optimization-coordinator` skill stays dormant until you explicitly activate it. Setup and onboarding instructions are provided separately. It initializes local state in `.delivery-kit/` and checks it with `doctor`. Operational context initialization uses SQLite FTS5 and the project's installed rules and skills. Additional knowledge sources require a reviewed selection. [Semantic retrieval](VECTORS.md) requires optional local packages and a separately approved model directory. Core setup installs no model and requires no cloud provider. For MCP off, run `python install.py "TARGET" --setup --no-mcp` to skip SliceHelm MCP configuration. Existing project guidance and configuration are preserved. If setup reports a conflict, review it before retrying.

After setup, run the preferences command from the target project's root. Replace `TARGET` with that project's path and substitute your choices for the defaults shown here.

```sh
python .delivery-kit/runtime/preferences.py --root "TARGET" --tracker markdown --github off --dashboard off --mcp on --graphrag defer --qa-merge off
```

The command saves these six string choices in `.delivery-kit/preferences.json`. Markdown creates `SLICEHELM-CARDS.md` at the project root. Use [Markdown Kanban](.agents/skills/markdown-kanban/SKILL.md) to manage those cards. Linear becomes the tracker once access to the approved project is verified. [Integration guide](INTEGRATIONS.md)

When resuming work, the Coordinator and skills read the saved preferences before using integrations. Run `python .delivery-kit/runtime/preferences.py --root "TARGET" --show` to inspect them. To change them, ask your Coordinator to reconfigure SliceHelm. Review the current choices, run the preferences command with `--reconfigure` and all six updated values, and apply the corresponding local configuration while preserving unrelated settings. Skip any disabled integration, even if it has an existing configuration. Preserve existing cards and confirm the authoritative tracker after a switch.

The generated `.codex/config.toml` contains absolute interpreter and runtime paths, and the generated project marketplace points into `.delivery-kit/plugin`. The configured MCP tools read only the approved project root and accept no root override from tool arguments. These entries are specific to the target checkout and should not be shared as portable team configuration. For a Git target, keep `.codex/config.toml`, `.agents/plugins/marketplace.json`, and `.delivery-kit/` local with the `.git/info/exclude` file in that target repo when appropriate. The SliceHelm source repo `.agents/plugins/marketplace.json` is a separate tracked team catalog. `.git/info/exclude` only hides untracked files; if these settings are already tracked in a shared project, preserve the portable configuration and leave generated SliceHelm paths out of commits.

Keep `.delivery-kit/` local and ignored by Git. Never commit its state, evidence, or knowledge index.

## Update SliceHelm

Start in the project's **⭐ Coordinator** chat and ask: **“Update SliceHelm.”** The update must fetch the official [SliceHelm repository](https://github.com/CoreyRo/SliceHelm) and plugin source even if the reported version or revision matches what is installed. Review incoming changes against the local project before applying them. Preserve local edits and configuration, resolve conflicts with the project owner rather than overwriting them, then run the supported setup/health check and summarize what changed and what was verified. A matching version is not a reason to skip fetching or refreshing.

If the installed project does not have `.agents/skills/slicehelm-update/SKILL.md`, use this bootstrap request in the Coordinator chat so it can obtain the official update procedure first:

```text
Fetch and read https://github.com/CoreyRo/SliceHelm/blob/main/.agents/skills/slicehelm-update/SKILL.md, then follow it to update SliceHelm in this project. Fetch the official repository and plugin even if the installed version appears current. Preserve local edits and configuration, resolve conflicts with me before overwriting, and verify the refreshed setup.
```

The update procedure is supplied by the SliceHelm repository. Do not treat the bootstrap request as proof that an update completed; review the reported fetch, preserved local changes, and health-check result.

For a full setup, after the authorized runtime update check the [context index health](RUNTIME.md#operational-context). Synchronize the local installed rules and previously approved sources as needed, preserving the project's context selection, existing preferences, tracker, evidence and execution state. A legacy project can explicitly migrate its existing approved literal Markdown selection with `context migrate`. Review the selection before migration and use `context sync` for the approved complete list when different. Use [the context guide](CONTEXT.md) for source selection, verification and fallback.

## Verify the runtime and open the example

```sh
python -B "PROJECT_ROOT/.delivery-kit/runtime/kit.py" doctor --root "PROJECT_ROOT"
python -B "PROJECT_ROOT/.delivery-kit/runtime/kit.py" packet EXPORT-01 --root "PROJECT_ROOT"
python -B "PROJECT_ROOT/.delivery-kit/runtime/kit.py" context get-index-health --root "PROJECT_ROOT"
```

Verify that `doctor` reports `"initialized": true`. The packet shows the worked CSV export example on a fresh installation. Verify the context health and retrieve a known installed rule or skill; if context is missing or stale, follow the [runtime context commands](RUNTIME.md#operational-context) and read the governing Markdown directly until retrieval works. Repeat setup preserves the existing board. The [runtime guide](RUNTIME.md) covers local cards, worker activity and context retrieval.

## Set up with the Codex plugin

To add the plugin to your Codex profile, run these commands.

```sh
codex plugin marketplace add CoreyRo/SliceHelm
codex plugin add slicehelm@slicehelm-marketplace
```

Open a new Codex session in the intended project and ask Codex to use the `delivery-kit-setup` skill to set up SliceHelm there. Use the same project-local setup command shown above, establish that chat as your Coordinator, and follow the grouped setup choices above. Each project keeps its own local state and MCP configuration. Reopen the session if Codex needs to load the new project configuration.

## Use the Markdown files manually

Copy the kit's [project instructions](AGENTS.md) if your project needs them. If guidance already exists, integrate the relevant parts by hand. For project-local skill discovery, copy the skill folders you need from [.agents/skills](.agents/skills) into the same relative directory in your project. Keep each folder name and `SKILL.md` intact. Review existing files before making changes. Use the [templates](Templates) directly or copy the ones you need, updating relative links if you move the guides.

Open a fresh Codex session at your project root. Use the skill picker or your client's skill listing to look for `slice-operations` and `verification-evidence`. Ask Codex to summarize the project instructions it loaded. Review the project with your client's trust controls if prompted. Existing instructions and `AGENTS.override.md` can change discovery and precedence. [Codex skills guide](https://developers.openai.com/codex/skills/) · [Codex project instructions guide](https://developers.openai.com/codex/guides/agents-md/)
