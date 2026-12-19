# Reconcile project instructions

From the project root, inspect the instructions that TeamStaq will use.

```sh
python -B .delivery-kit/runtime/kit.py instructions audit
python -B .delivery-kit/runtime/kit.py instructions explain
```

The first unambiguous declaration wins in this order.

1. `AGENTS.override.md`
2. `AGENTS.md`
3. `AGENTS.software-delivery-kit.md`

Only standalone TeamStaq preferences for report language, report format and test command participate. Names are case insensitive. Values retain their case. A test command is data and never runs during reconciliation.

For example, an override containing `TeamStaq report format = concise` takes precedence over a project declaration of `TeamStaq report format = detailed`. The compiled context automatically excludes the lower preference. The audit lists both locations in `omitted`. Keeping both files intact preserves the fallback if you remove the override later.

## Resolve uncertainty

- Check `review` for conflicting values in one file or disagreements involving GitHub, dashboard, MCP or QA merge gates. Each entry identifies the source and next action. Keep affected work paused until the owner resolves the disagreement. A missing QA merge choice means off.
- Inspect the surrounding sections for each `semanticReview` hint. This is a heuristic. Read domain rules, approvals, exceptions and holds directly. Repeated prose can have different scopes. Reconciliation preserves it, fenced examples and HTML comments.
- Run `instructions verify` after corrections. Refresh only approved context sources if the index is stale. A successful verification cannot settle a disagreement expressed in prose.

## Optional source cleanup

Preview deletion of identical declarations repeated in one owner file with `instructions reconcile --migrate`. To **also remove the lower project fallback** when an override wins, use the following preview. Review every entry in `migration` and preserve any deliberate fallback by omitting `--resolve-shadows` from both commands.

```sh
python -B .delivery-kit/runtime/kit.py instructions reconcile --migrate --resolve-shadows
python -B .delivery-kit/runtime/kit.py instructions reconcile --migrate --resolve-shadows --snapshot PREVIEW_ID --apply
python -B .delivery-kit/runtime/kit.py instructions verify
```

Replace `PREVIEW_ID` with the reviewed `snapshot` hash. The expanded cleanup binds that hash to the source files, cleanup mode and proposed deletions. Preview again after changing files or switching modes. Cleanup skips the managed companion and refuses unresolved conflicts. Plain `instructions reconcile --apply` only saves a private snapshot. Keep backups local.

To undo a cleanup, review `instructions restore --snapshot PREVIEW_ID` before repeating it with `--apply`. Restore replaces the saved files and can overwrite later changes. Preserve intervening work first.
