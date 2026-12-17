# SliceHelm Dashboard

Initialize the project and create tasks with SliceHelm, then run the dashboard command from any directory.

```sh
python plugins/software-delivery-kit/runtime/kit.py dashboard --root PATH_TO_PROJECT --open
```

Use the printed loopback address to open the page manually. The default port is 8765. Pass `--port 0` to select an available port. Press Ctrl+C in the terminal to stop it.

The page refreshes every five seconds and reads the selected project's local state. It shows tasks by status, open or missing prerequisites, tracker links, worker checkpoints, verification evidence summaries, and the 20 most recent activity events. Each prerequisite stays open until its task is marked done. A known task or worker timestamp aged at least 24 hours is marked stale. Missing or invalid timestamps are marked as freshness unknown.

The server binds to `127.0.0.1` and supports read-only requests. The page shows task titles, identifiers, statuses, tracker links, dependencies, worker identifiers, and event metadata. Keep the server on a trusted local machine. Task acceptance text, evidence paths, and freeform event summaries are omitted from the page.
