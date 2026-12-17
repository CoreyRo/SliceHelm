# SliceHelm Dashboard

The dashboard defaults to off. The Coordinator offers it only when `dashboard=on` is saved in `.delivery-kit/preferences.json`. Ask your Coordinator to change the preference. After setup, run this command from the target project root.

```sh
python .delivery-kit/runtime/kit.py dashboard --root . --open
```

Use the printed loopback address to open the page manually. The default port is 8765. Pass `--port 0` to select an available port. Press Ctrl+C in the terminal to stop it.

The page refreshes every five seconds and reads the selected project's runtime state. Keep Markdown delivery cards in `SLICEHELM-CARDS.md` when Markdown is your tracker. It shows tasks by status, open or missing prerequisites, tracker links, worker checkpoints, verification evidence summaries, and the 20 most recent activity events. Each prerequisite stays open until its task is marked done. A known task or worker timestamp aged at least 24 hours is marked stale. Missing or invalid timestamps are marked as freshness unknown.

The server binds to `127.0.0.1` and supports read-only requests. The page shows task titles, identifiers, statuses, tracker links, dependencies, worker identifiers, and event metadata. Keep the server on a trusted local machine. Task acceptance text, evidence paths, and freeform event summaries are omitted from the page.
