# Install SliceHelm

Use the [one-paste Codex request](README.md#start-with-codex) from the root of the project you want to set up, or follow the Python steps below. The project directory must already exist. Core setup uses Python 3.10 or newer and public repository access. It requires no external tracker or model-provider account.

## Run the Python installer

Get a local clone of the public repository outside the project you are setting up and review its installer. Replace `TARGET` with the path to the existing project directory.

```sh
git clone https://github.com/CoreyRo/SliceHelm.git
cd SliceHelm
python install.py "TARGET" --setup
```

The setup command installs runtime files, templates, project instructions, and seven skills. It adds project-local MCP configuration, initializes local state in `.delivery-kit/`, and checks it with `doctor`. Existing project guidance and configuration are preserved. If setup reports a conflict, review it before retrying.

The generated `.codex/config.toml` contains absolute interpreter and runtime paths, and the generated project marketplace points into `.delivery-kit/plugin`. These entries are specific to the target checkout and should not be shared as portable team configuration. For a Git target, keep `.codex/config.toml`, `.agents/plugins/marketplace.json`, and `.delivery-kit/` local with the `.git/info/exclude` file in that target repo when appropriate. The SliceHelm source repo `.agents/plugins/marketplace.json` is a separate tracked team catalog. `.git/info/exclude` only hides untracked files; if these settings are already tracked in a shared project, preserve the portable configuration and leave generated SliceHelm paths out of commits.

Keep `.delivery-kit/` local and ignored by Git. Never commit its state, evidence, or knowledge index.

## Verify the runtime and open the example

```sh
python -B "PROJECT_ROOT/.delivery-kit/runtime/kit.py" doctor --root "PROJECT_ROOT"
python -B "PROJECT_ROOT/.delivery-kit/runtime/kit.py" packet EXPORT-01 --root "PROJECT_ROOT"
```

Verify that `doctor` reports `"initialized": true`. The packet shows the worked CSV export example on a fresh installation. Repeat setup preserves the existing board. The [runtime guide](RUNTIME.md) covers local cards and worker activity.

## Set up with the Codex plugin

To add the plugin to your Codex profile, run these commands.

```sh
codex plugin marketplace add CoreyRo/SliceHelm
codex plugin add slicehelm@slicehelm-marketplace
```

Open a new Codex session in the intended project and ask Codex to use the `delivery-kit-setup` skill to set up SliceHelm there. Use the same project-local setup command shown above. Each project keeps its own local state and MCP configuration. Reopen the session if Codex needs to load the new project configuration.

## Use the Markdown files manually

Copy the kit's [project instructions](AGENTS.md) if your project needs them. If guidance already exists, integrate the relevant parts by hand. For project-local skill discovery, copy the skill folders you need from [.agents/skills](.agents/skills) into the same relative directory in your project. Keep each folder name and `SKILL.md` intact. Review existing files before making changes. Use the [templates](Templates) directly or copy the ones you need, updating relative links if you move the guides.

Open a fresh Codex session at your project root. Use the skill picker or your client's skill listing to look for `slice-operations` and `verification-evidence`. Ask Codex to summarize the project instructions it loaded. Review the project with your client's trust controls if prompted. Existing instructions and `AGENTS.override.md` can change discovery and precedence. [Codex skills guide](https://developers.openai.com/codex/skills/) · [Codex project instructions guide](https://developers.openai.com/codex/guides/agents-md/)
