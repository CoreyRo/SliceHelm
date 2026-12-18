# Optional tracker integrations

SliceHelm defaults to Markdown tracking in `SLICEHELM-CARDS.md` at the project root. PM records the approved slice, milestone and child relationships, acceptance criteria, and verified blockers there. Use [Markdown Kanban](.agents/skills/markdown-kanban/SKILL.md) and the [slice template](Templates/Slice.md). With `tracker=linear`, confirm access to the intended Linear project and keep that project authoritative. PM verifies native parent and milestone relationships in the tracker. GitHub is a separate integration and defaults to off. Read `.delivery-kit/preferences.json` before using an integration and skip disabled integrations. Ask the Coordinator to change choices using the [setup guide](INSTALL.md#run-the-python-installer).

The [local context subsystem](CONTEXT.md) is available without either remote tracker integration. Its project-scoped MCP tools are read-only. Remote tracker writes require the enabled integration, approved destination and separate write authority. Follow [project administration](.agents/skills/project-administration/SKILL.md) for connector updates and [board reconciliation](.agents/skills/board-reconciliation/SKILL.md) for tracker discrepancies.

If the integration is selected and your Codex session already has an approved GitHub or Linear connected app, ask Codex to discover its available read tools, confirm the exact repository or project, and read only that scope. This is a manual workflow. A standalone Python process cannot discover or reuse the host session's connected-app grant. If the tools are unavailable, use local cards or explicitly approve direct API reads as described below.

## Direct API setup

With `github=on` or `tracker=linear`, run only the sync for the enabled provider and approved scope. Run the following from the kit checkout. Pass the real delivery workspace with `--root`, or use `--root .` when the checkout is itself the delivery workspace. Inject credentials into the process environment through your shell or secret manager. Treat repository names, project UUIDs, and the target workspace as separate choices. Each sync command requires `--allow-network` and an exact scope.

| Provider | Environment variable | Approved scope and permissions |
| --- | --- | --- |
| GitHub | `GITHUB_TOKEN` | Use the exact `OWNER/REPO` and a fine-grained credential scoped to that repository with **Issues: Read-only**. The adapter reads GitHub Cloud repository issues, excluding pull requests. [GitHub Issues API](https://docs.github.com/en/rest/issues/issues#list-repository-issues) |
| Linear | `LINEAR_API_KEY` | Use a personal API key with read access limited to the relevant teams where supported. In the approved project, use **Copy model UUID** from Linear's command menu. Use that UUID for `--scope`. [Linear GraphQL and authentication](https://linear.app/developers/graphql) |

```sh
python -B plugins/software-delivery-kit/runtime/kit.py init --empty --root .
python -B plugins/software-delivery-kit/runtime/kit.py integrations status --root .
python -B plugins/software-delivery-kit/runtime/kit.py integrations sync github --scope OWNER/REPO --allow-network --root .
python -B plugins/software-delivery-kit/runtime/kit.py integrations sync linear --scope PROJECT_UUID --allow-network --root .
```

The credential variables supply request headers only. Keep tokens out of command arguments, project files, and chats. The client uses HTTPS at fixed provider hosts and declines redirects. Linear uses an HTTP POST carrying a GraphQL read query. Both providers' responses are checked against the approved scope. The CLI reports only cache metadata, counts, credential presence, and sanitized failures. The local state contains selected issue content, which may be confidential. Keep `.delivery-kit/` out of shared commits and exports unless the content is approved for sharing.

## Cache and recovery

- Read the complete approved scope at intake, scope changes and closure. The first sync is full. Use `--full` at subsequent boundaries to reconcile removed, archived or moved records. Between boundaries request deltas and follow only affected dependencies. Cache age alone never forces a full refresh. Use a credential with complete read visibility into the approved scope. A full refresh reflects the records visible to that credential.
- Other refreshes query records updated since the previous successful sync started, with a two-minute overlap. The scope's prior records, local cards, and snapshots of other scopes survive. Each scoped import commits only after all pages succeed. If a page fails or a competing sync saves first, retry after checking the error. Any existing snapshot remains readable.
- `integrations status` works offline and shows the last successful sync and full-refresh times. It marks a scope stale after one hour. This age describes when the cache was fetched. Confirm current details in the tracker before starting work.
- Imported rows use stable provider-prefixed local IDs and carry the provider issue number or Linear issue key and URL. They are cached copies. Keep local delivery decisions on local cards because refreshes can overwrite edits to imported rows.
- The GitHub adapter imports issue title, body, URL, and coarse open or closed status. Linear adds same-project parent links and maps workflow state types. Remote blockers, GitHub sub-issues and Projects fields, comments, assignees, and milestones require confirmation in the source tracker. The cache stores up to 4,000 characters of issue text as reference. Use the source and the approved delivery card for actual acceptance criteria.
- A fetch stops at 100 pages of 50 rows and rejects individual responses above 4 MiB. The shared local state has its own 8 MiB limit. For scopes beyond those limits, use approved connector reads or record the approved slice manually.

Development verification uses mocked providers. Live account access should be verified separately in the intended environment.

## Handoff preview and reconciliation

Use a stable destination reference such as the tracker project and issue or the repository and PR number. Select the configured target (`markdown`, `linear`, or `github`) or use `local` for a local draft. Preview returns a stable `id`, a change-sensitive `payloadHash`, and a payload containing verified evidence. The ID derives from the scope, target type, destination reference, and mode. Keep those values consistent across retries. For Linear and GitHub, evidence includes IDs, kinds, digests, and file and test counts. Raw settings and project-local paths stay in the local record. The payload hash still covers the full verified evidence, including its input identities and settings.

```sh
python -B kit.py handoff preview EXPORT-01 --root PROJECT --target local --target-id review-summary --mode review --evidence EVIDENCE_ID
python -B kit.py handoff reconcile EXPORT-01 --root PROJECT --target local --target-id review-summary --mode review --evidence EVIDENCE_ID --readback reports/readback.json
```

Repeat `--evidence` for distinct records. Modes are `progress`, `review`, `completion`, and `release`. Completion and release require verified integrated or final evidence on the scope card. For non-release handoffs across unrelated commits supply matching current `--setting KEY=VALUE` values for reused records. Release still requires the exact head. Pass `--require-integrated` to require it for progress or review. Disabled targets return `disabled`.

For reconciliation, look up the preview ID in the approved destination and save the current readback as project-relative JSON. Use JSON `null` only after confirming no matching record exists. For one matching record, use `{"id":"PREVIEW_ID","payloadHash":"STORED_HASH","recordId":"DESTINATION_RECORD_ID"}` with the ID and payload hash stored on that record. If several records match or the lookup is inconclusive, resolve the conflict before running reconciliation. The command returns `create` for confirmed absence, `skip` for the same payload hash, or `update` with the existing record ID when the hash differs. A different identity is rejected.

These commands only print a plan. Review the payload for approved disclosure before any external write. Use the authorized destination's conditional update or idempotency mechanism when available, save the ID and hash on the record, and read it back after any write. Repeat the lookup before retrying an uncertain write.
