# AGENTS.md

## Project workflow

- Read the project's README and any instructions for the files you will touch. Keep this kit's defaults subordinate to established project rules and the user's authorized scope.
- Start with one end-to-end user outcome. Identify the normal entry point, the expected result, known exclusions, and an observable acceptance check. If the project uses a tracker, follow its ownership, approval, and status conventions.
- Keep work small and preserve existing changes. Assign independent work only when approved, with clear ownership and dependencies.
- Run the project's focused checks for the affected behavior. Once the slice is integrated, exercise the real user workflow and run the project's applicable regression and build checks. Record the revision, commands, results, and any missing evidence.
- Follow the project's review, merge, and release controls. Treat an authorization for one step as limited to that step.
- When editing this kit, preserve generic examples and attribution, check relative links and skill frontmatter, and run `python -B -m unittest discover -s tests -v` when changing the installer.
