# Worker capacity

Start each new assignment in [Normal Work](.agents/skills/normal-work/SKILL.md). When orchestration is enabled, one primary Coordinator directly assigns specialists on demand. Each logical department has a default ceiling of four concurrent execution subagents. The primary Coordinator is outside these limits. Delegate only authorized independent work and fill available productive capacity. Department limits are independent, and actual host capacity, project rules and shared resources still constrain launches. Codex chooses its own default when its concurrency setting is unset.

Configure Codex for at least seven subagents if you plan to use [Swarm](.agents/skills/swarm/SKILL.md). Explicit Swarm authorization for the current assignment permits seven concurrent execution subagents per department when enough independent work and host capacity are available. Keep prerequisite work serial. Follow [department delegation](.agents/skills/department-delegation/SKILL.md) for assignment tracking, verified launches, capacity refills and completion.

## Set the Codex limit

1. Open your user Codex config at `~/.codex/config.toml` (typically `%USERPROFILE%\.codex\config.toml` on Windows). If you configured a custom Codex home, open its `config.toml` instead. Save a local backup of the existing file or record the old setting so you can restore it.
2. Find the existing `[agents]` table and add or update `max_concurrent_threads_per_session` inside it, preserving its other settings. If the table is absent, add it once. If the config already uses a dotted key or inline table for this setting, edit the existing definition. Keep a single definition and avoid duplicate TOML tables. If you find the legacy alias `max_threads`, replace it with the current key and keep only the current key.
3. Use `7` for a seven-worker Swarm. To allow up to ten spawned threads, use `10` in the same setting. The setting counts open spawned-agent threads and excludes the primary thread. The user applies the change explicitly. TeamStaq setup leaves the user configuration as it finds it. [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)

   ```toml
   [agents]
   max_concurrent_threads_per_session = 7
   ```

4. Save the file and start a fresh Codex session. Check whether the session starts without a configuration error. If your client reports available worker slots, compare that count with the configured limit. If it does not and you want to verify actual capacity, authorize one controlled session with enough short, independent read-only checks, such as summarizing separate public docs. Ask the Coordinator to report the peak number of concurrently open worker threads and any launch limit it observes. Have it stop and close all workers before ending the session. Treat the observed count as specific to that session.
5. To reduce the Codex limit, set the same key to a smaller number and start a fresh session. To restore the previous configuration, undo the change or restore the backup if there were no intervening edits. If the key was previously absent, remove it so Codex selects its default. For a lower limit on one project or assignment, put that limit in its instructions and use the smaller of that limit and the slots actually available.
