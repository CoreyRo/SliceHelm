# SliceHelm local runtime

Use Python 3.10 or newer. From a kit checkout, call
`python -B plugins/software-delivery-kit/runtime/kit.py --help`.
The examples below use `kit.py` as shorthand for that entry point. Run commands
from the approved project directory or pass `--root PROJECT` after the command.

## Set up and try one slice

1. Run `python -B kit.py doctor --root PROJECT` to check the project-local
   state and availability of optional commands.
2. Run `python -B kit.py init --root PROJECT`. First setup creates
   `.delivery-kit/state.json` with a labeled CSV export example. Use
   `init --empty` for a clean board. Repeat setup preserves existing state.
3. Run `python -B kit.py packet EXPORT-01 --root PROJECT` to inspect the
   example. Use the [slice template](Templates/Slice.md) to plan an authorized
   change before starting it. See the [delivery guide](02-Delivery.md) for the
   CSV scenario and integrated acceptance workflow.

Commands emit JSON. These examples assume your shell is in the target project.

```text
python -B kit.py card add EXPORT-02 --title "Export selected columns" --acceptance "Downloaded CSV contains exactly the selected columns"
python -B kit.py card add EXPORT-02.1 --parent EXPORT-02 --title "Respect the column selection" --acceptance "Export two selected columns and inspect the header"
python -B kit.py start EXPORT-02
python -B kit.py card status EXPORT-02.1 in_progress
python -B kit.py card status EXPORT-02.1 done
python -B kit.py card status EXPORT-02 review
python -B kit.py handoff EXPORT-02
python -B kit.py card status EXPORT-02 done
```

Use `--blocked-by CARD` once per prerequisite when creating a card. `start`
checks the exact parent ID, child plan and blockers before changing the parent
status. It reports internal dependencies for sequencing and leaves all child
statuses alone. A blocked start returns exit code 2 with the packet and reason.
Verify integrated acceptance before marking the parent done.

`handoff CARD` prints the local work packet. `handoff preview CARD` and
`handoff reconcile CARD` plan an evidence-aware handoff for a chosen
destination. See [the reconciliation workflow](INTEGRATIONS.md#handoff-preview-and-reconciliation).
`build-cache plan` and `build-cache verify` fingerprint declared build inputs
and verify artifact receipts. See [the evidence guide](EVIDENCE.md#handoff-evidence-and-build-receipts).

## Worker activity

Use `worker claim WORKER --card CARD --file relative/path --resource NAME
--summary "Scope"` before shared local work. Repeat `--file` and `--resource`
to reserve more lanes. Claims intersecting an active path, including nested
directories, or named resource are rejected. `worker update WORKER --summary
"Checkpoint"` records a handoff update. `worker stop WORKER --summary "Result"`
releases claims. `activity` lists recent events and workers. If a worker goes
silent, confirm it stopped before releasing its claim.

State writes use an exclusive directory lock and atomic replacement. In case
of a crash that leaves `.delivery-kit/state.lock`, confirm all writers are
stopped before removing that empty lock directory. The runtime creates an
internal `.delivery-kit/.gitignore` to keep new state out of regular Git
staging. Review the Git index separately if state was already tracked.

## Read-only stdio MCP

Launch a local MCP client process with `python -B kit.py mcp --root
ABSOLUTE_PROJECT_PATH`. A client launching the bundled command
`python -B runtime/kit.py mcp` can instead set `DELIVERY_KIT_ROOT` to the
absolute path of the explicitly approved, initialized project. Launch one
process for each authorized root. The client should configure the root in
its launch settings. Tool arguments cannot supply or override it.

The server advertises `status`, `packet`, and literal local `search`. Search
reads an explicitly built [knowledge index](KNOWLEDGE.md). Requests and
results have size limits. A process without an approved root can advertise
its catalog and denies tool calls. The server exits when its input closes.
