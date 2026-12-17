---
name: project-administration
description: Set up or reconcile software project administration, including decision records, ownership, backlog tracking, and delivery checkpoints.
---

# Project administration

Use this skill when asked to establish project operations, onboard an existing project, or reconcile delivery records. Start with the requested outcome, explicit approvals and pauses, and the smallest set of existing records that establishes their state.

1. Inventory existing sources and owners before creating anything. Map requirements and decisions to product records, outcomes to the roadmap, task status and dependencies to the tracker, implementation to versioned code, verification to evidence records, and team contacts to the roster.
2. Fill gaps within the request. Read `.delivery-kit/preferences.json` on resume. With `tracker=markdown`, use the root `SLICEHELM-CARDS.md` as the source of truth through [Markdown Kanban](../markdown-kanban/SKILL.md). With `tracker=linear`, use the explicitly approved Linear project and treat local exports as derived records. Assign accountability only when an owner has been designated.
3. Give each requested slice a stable key, a parent with an end-to-end scenario, and child cards with observable acceptance criteria. Verify the full parent and child set at intake before implementation. Update changed records during work and reconcile the full set at closure from recorded changes and the [QA handoff](../department-delegation/SKILL.md). All departments reuse the scoped verdict on resume without repeating tests, review or status reads. Send only gaps, contradictions or relevant changes to the designated QA owner. Record explicit project owner opt-in to [QA merge](../slice-operations/SKILL.md), its scope and any restrictions or revocation. Require both `qa_merge=on` and `github=on`. For missing, legacy or disabled settings, QA signs off and hands back to the owner without merging or prompting. Respect opt-outs, protections, required approvals, release controls and connector write verification.
4. For authorized connector writes, confirm the integration is enabled and identify the owning destination, audience and stable record key. Share only evidence summaries and links approved for that audience. Connector approval does not authorize disclosure of private or other-project evidence. Omit unapproved details and links. Read the destination first and post the intended change once. Read back from the same destination to verify the result. If a write times out or its result is unclear, reconcile the destination before retrying so the same update is applied only once. During an opt-out, use the approved local record where applicable and skip calls to the disabled integration. Re-enabling an integration requires separate authorization to publish any earlier updates. Summaries should reflect owning sources.
5. Close with the outcome, evidence, open decisions, current approvals, and any remaining pause. Record only work the user asked to track.

## Establish or resume the Coordinator

During initial setup, make the current chat the project's primary Coordinator. Tell the owner to send project requests to this chat so approvals, scope, and delivery decisions stay together. On resume, use the established primary Coordinator chat.

At initialization or resume, inspect the primary Coordinator title when available. If necessary, remove any existing leading star markers and prepend one `⭐ `, preserving the rest of the title. Use the host's supported `mcp__codex_app__set_thread_title` tool for that chat when available and verify the title when the host exposes it. Skip the call if the title already matches. Keep worker titles unchanged. If the tool is unavailable or one attempt fails, ask the owner to add one leading ⭐ manually in the chat sidebar and continue.

Before setup, collect the setup choices together using the delivery-kit-setup skill. When an older setup has no saved profile or the owner asks for changes, use that skill to configure it. Confirm any proposed tracker migration separately and preserve existing records. Follow the [project knowledge skill](../project-knowledge/SKILL.md) for the selected knowledge route.

For **Export filtered orders as CSV**, keep the choice of CSV fields and filters in the product record and track delivery under `EXPORT-01`. A request to plan the export authorizes preparing its delivery records within the granted scope. Preserve the implementation pause until the slice is approved to start.
