# Keep project chats current

Use the installed runtime from an initialized project with orchestration enabled. These commands read local files and maintain a roster. Only the host can create or contact chats, verify their identities and confirm that they loaded the instructions.

Run `python -B .delivery-kit/runtime/kit.py refresh recommend` to see candidates based on project files and enabled features. Reuse suitable project chats first. Create a department only when authorized work needs it. A suggestion neither assigns staff nor starts work.

## Adopt known chats

Verify the host thread IDs and their worktree with the owner or trusted project records. Save an explicit JSON file under the ignored project directory, for example `.delivery-kit/roster.json`. Replace the example path with the absolute worktree path. Keep thread IDs private and use short, distinct aliases for member IDs. Use the same worker IDs when claiming work.

```json
{
  "project": "/work/example",
  "members": [
    {"id": "main", "kind": "coordinator", "thread": "host-main", "status": "active"},
    {"id": "web", "kind": "department", "thread": "host-web", "status": "active"},
    {"id": "ui1", "kind": "worker", "thread": "host-ui1", "department": "web", "status": "active"},
    {"id": "ui2", "kind": "worker", "thread": "host-ui2", "department": "web", "status": "paused"}
  ]
}
```

```sh
python -B .delivery-kit/runtime/kit.py refresh adopt --file .delivery-kit/roster.json
python -B .delivery-kit/runtime/kit.py refresh plan
```

Adoption preserves omitted members, assignments, holds and claims. Reimport a member to change its status. Status changes clear its old acknowledgment. Never copy a roster or state between worktrees. Imports cannot assign a second primary coordinator, rebind an alias or carry acknowledgments.

## Deliver a refresh

When a registered worker returns, include its exact alias in the usual local request.

```sh
python -B .delivery-kit/runtime/kit.py context get-context --recipient ui1 --role implementation --task "Check the approved scope"
```

A pending worker receives full applicable instructions and a private `refresh` object. Read the changed sources listed in `refresh.changed` when relevant. If `reload` is true, reload the applicable instructions in full. Keep all holds and existing assignments. A deferred response has no receipt and requires no action until the member is eligible again.

After the recipient confirms the instructions through the approved host, use the returned `refresh.revision` and `refresh.receipt` together. The receipt ties that reply to one registration, worktree, baseline and workflow revision. It cannot authenticate the host. Reading a packet never clears the claim gate.

```sh
python -B .delivery-kit/runtime/kit.py refresh ack --id ui1 --revision REVISION --receipt RECEIPT
```

## Manual host delivery

1. After workflow changes or before reuse, run `refresh plan`. It reports the current revision and member aliases. The updates list groups recipients by changed source paths since their last verified revision. If there is no retained baseline, reload applicable rules in full. Keep these path lists local. `refresh status` returns the same read-only snapshot. Instructions, local profile, preferences, policy, installed runtime and skill Markdown contribute to the revision. Ordinary assignment changes do not.
2. Send only pending active members the project, revision and changed instructions through the approved host. Require each recipient to reload applicable rules, keep existing assignments and holds, and confirm that exact revision. Leave paused, inactive and disabled members deferred. Confirm eligibility separately before changing status.
3. Only after the named recipient confirms, record its acknowledgment with the revision it returned. For example, replace REVISION below with the confirmed hash.

```sh
python -B .delivery-kit/runtime/kit.py refresh ack --id ui1 --revision REVISION
```

If the host is unavailable, leave the refresh pending. A stale reply cannot acknowledge a new revision. An acknowledgment records the operator's report and grants no authority to resume, merge or deploy.
