---
name: project-administration
description: Route “Install TeamStaq”, “Update TeamStaq” and “Optimize my project”. Reconcile project ownership, records and delivery checkpoints.
---

# Project administration

Use this skill when asked to establish project operations, onboard an existing project, or reconcile delivery records. Start with the requested outcome, explicit approvals and pauses, and the smallest set of existing records that establishes their state.

Only administer enabled responsibilities. When Kanban is disabled, preserve existing boards and skip tracker reads, writes and card prerequisites. Use [board reconciliation](../board-reconciliation/SKILL.md) for scoped tracker assessment, and [department routing](../department-delegation/SKILL.md) for status receipts.

1. Inventory existing sources and owners before creating anything. Map requirements and decisions to product records, outcomes to the roadmap, task status and dependencies to the tracker, implementation to versioned code, verification to evidence records, and team contacts to the roster.
2. Fill gaps within the request. Read `.delivery-kit/preferences.json` on resume. With `tracker=markdown`, use the root `TEAMSTAQ-CARDS.md` as the source of truth through [Markdown Kanban](../markdown-kanban/SKILL.md). With `tracker=linear`, use the explicitly approved Linear project and treat local exports as derived records. Assign accountability only when an owner has been designated.
3. Follow [slice planning](../slice-planning/SKILL.md) for parent, milestone and child relationships. PM administers the approved tracker and records QA verdict links on cards and release notes. Only administer enabled responsibilities. When Kanban is disabled, preserve existing boards and skip tracker reads, writes and card prerequisites. Use [board reconciliation](../board-reconciliation/SKILL.md) to resolve gaps and [department routing](../department-delegation/SKILL.md) for verified events. Record explicit project owner opt-in to [QA merge](../slice-operations/SKILL.md), its scope, restrictions or revocation. Respect the saved preferences, connector permissions and review/release controls.
4. For authorized connector writes, confirm the integration is enabled and identify the owning destination, audience and stable record key. Share only evidence summaries and links approved for that audience. Connector approval does not authorize disclosure of private or other-project evidence. Omit unapproved details and links. Read the destination first and post the intended change once. Read back from the same destination to verify the result. If a write times out or its result is unclear, reconcile the destination before retrying so the same update is applied only once. During an opt-out, use the approved local record where applicable and skip calls to the disabled integration. Re-enabling an integration requires separate authorization to publish any earlier updates. Summaries should reflect owning sources.
5. Close with the outcome, evidence, open decisions, current approvals, and any remaining pause. Record only work the user asked to track.

## Project lifecycle

Use `python -B .delivery-kit/runtime/kit.py` from the confirmed project root for the commands below. On an older installation check command availability first.

- **Install TeamStaq** · Check existing instructions, saved choices, roster and holds first. Follow delivery-kit-setup for a new installation. Initial setup records discovery categories locally. Preview a rescan with `adopt` and check the detected scenario and signals against actual project files. Use `adopt --apply` only to update the approved local profile. Keep uncertain findings provisional. Never seed demo tasks in a real project.
- **Update TeamStaq** · Follow [teamstaq-update](../teamstaq-update/SKILL.md). Preserve local policy, identity, assignments and approvals. For an authorized migration with knowledge and context enabled use `migrate preview SOURCE`, review the exact changes and obtain approval of the digest before `migrate apply SOURCE --approve SHA256`. Preview again if inputs change.
- **Optimize my project** · Inspect `doctor`, `optimize` and `metrics`. For authorized automatic cleanup run `optimize --auto` once. Keep the restore ID. Report measured findings separately from estimates. Preview `policy set` with supported options. Repeat with `--apply` only after approval and check `policy verify`. Keep indexing, data disclosure, provider work and changes to project scope separately authorized.

After setup or a rule change run `instructions audit` and preview `instructions reconcile`. Use `--migrate --resolve-shadows` only for explicitly approved fallback removal with its own preview and `--snapshot`. Preserve domain rules, stricter gates and holds. Resolve conflicts before applying a reviewed snapshot with `instructions reconcile --apply`. Run `instructions verify` and `doctor` before reporting success.

## Establish or resume the Coordinator

Check the saved roster against accessible project chats using supported host tools. Reuse the verified primary Coordinator. Only designate the current chat for a new project with no prior Coordinator. If identity or access is uncertain, report the gap and preserve the existing mapping. Never duplicate a missing or inaccessible chat. Tell the owner where to send requests.

At initialization or resume, inspect the primary Coordinator title when available. If necessary, remove any existing leading star markers and prepend one `⭐ `, preserving the rest of the title. Use the host's supported `mcp__codex_app__set_thread_title` tool for that chat when available and verify the title when the host exposes it. Skip the call if the title already matches. Keep worker titles unchanged. If the tool is unavailable or one attempt fails, ask the owner to add one leading ⭐ manually in the chat sidebar and continue.

Before setup, collect the setup choices together using the delivery-kit-setup skill. When an older setup has no saved profile or the owner asks for changes, use that skill to configure it. Confirm any proposed tracker migration separately and preserve existing records. Follow the [project knowledge skill](../project-knowledge/SKILL.md) for the selected knowledge route.

### Refresh existing chats

With orchestration enabled, review `refresh recommend` against actual roles and project needs. For approved mappings use `refresh adopt --file PATH`, then `refresh plan`. Local records cannot discover, create, contact or verify real chats. Use authorized host actions only. Preserve each recipient's identity, active scope, holds and unfinished work. At a safe checkpoint send active recipients only their relevant changes. Defer inactive chats until their next authorized use. Never wake the entire roster. Keep inaccessible recipients pending. Use `context get-context` with `--recipient ID` for returning members. Defer paused recipients. On pending `refreshRequired`, deliver the listed changes before dispatch. After confirmation record `refresh ack --id ID --revision HASH --receipt TOKEN` from the refresh packet. For manual delivery without context, omit the receipt. Read back `refresh status` and report outstanding recipients separately.

For **Export filtered orders as CSV**, keep the choice of CSV fields and filters in the product record and track delivery under `EXPORT-01`. A request to plan the export authorizes preparing its delivery records within the granted scope. Preserve the implementation pause until the slice is approved to start.
