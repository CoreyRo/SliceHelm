# Install the Software Delivery Kit

Open a terminal and clone the public kit somewhere outside your project. In the commands below, replace `PATH_TO_EXISTING_PROJECT` with the path to your project's root directory.

```sh
git clone https://github.com/CoreyRo/software-delivery-kit.git
cd software-delivery-kit
python install.py "PATH_TO_EXISTING_PROJECT" --dry-run
python install.py "PATH_TO_EXISTING_PROJECT"
```

The installer uses Python 3 and its standard library. Use your normal Python 3 launcher, such as `python3` or `py -3`, where applicable. The target directory must exist. Review the dry run before applying it.

The installer copies seven skill files to `.agents/skills/` and copies the root instructions. When the project already has different `AGENTS.md` instructions, it preserves them and writes the kit instructions as `AGENTS.software-delivery-kit.md` for manual review. Codex discovers `AGENTS.md`; the companion is a reference you can merge into existing guidance where it fits. Identical files are skipped on repeat runs. Conflicting skill or companion files and unsafe links block installation. Review the proposed destination changes in Git before committing them.

## Manual Markdown setup

1. Open the public kit in GitHub or from a local clone.
2. If your project has no root `AGENTS.md`, copy the kit's [AGENTS.md](AGENTS.md) there. If your project already has instructions, review the kit guidance and add only the parts that fit.
3. For project-local skill discovery, copy the desired folders from [.agents/skills](.agents/skills) into `.agents/skills/` at your project root. Keep each folder name and `SKILL.md` intact. Review any same-name file before copying. You can also read the skills as ordinary Markdown without installing them.
4. Use the [templates](Templates) and [setup guide](01-Setup.md) directly from the kit, or copy the templates you need. When copying guides, preserve their relative links or update them in your project.

## Verify in Codex

Open a fresh Codex session at your project root. Review and trust the project using your client's project controls if prompted. Check the skill picker or use the client's skill listing to look for `slice-operations` and `verification-evidence`. Ask Codex to summarize the project instructions it loaded. Existing project instructions and `AGENTS.override.md` files can affect discovery and precedence, and instructions closer to the working directory take precedence when they conflict. Follow the official [skills guide](https://developers.openai.com/codex/skills/) and [AGENTS.md guide](https://developers.openai.com/codex/guides/agents-md/) for your client.
