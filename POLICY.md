# Project policy and instruction review

Run these examples from the installed project root. Commands use local files only. The owner controls policy changes. A setting never activates a feature, lifts a hold, grants Swarm authority, waives required checks or permits publication.

## Set a project constraint

Preview the intended changes first. Add `--apply` to save the same choices in `.delivery-kit/policy.json`. The output includes the previous values for reversal. Clear a key to inherit the kit default again.

```sh
python -B .delivery-kit/runtime/kit.py policy show
python -B .delivery-kit/runtime/kit.py policy set --normal-workers 2 --regression milestone --communications concise
python -B .delivery-kit/runtime/kit.py policy set --normal-workers 2 --regression milestone --communications concise --apply
python -B .delivery-kit/runtime/kit.py policy verify
python -B .delivery-kit/runtime/kit.py policy set --clear regression --apply
```

| JSON key | Allowed values | Effect |
| --- | --- | --- |
| `normal_workers` | Integer 0–4 | Limit concurrent execution workers in each department during Normal Work. |
| `swarm_workers` | Integer 0–7 | Limit concurrent execution workers in each department during explicitly activated Swarm. |
| `regression` | `slice`, `milestone` | Schedule remaining full regression at the chosen boundary. Keep required earlier checks, smoke, acceptance and release gates. |
| `evidence` | `fresh` | Require evidence matching the current target. Reuse results already valid for that target. |
| `communications` | `concise`, `detailed` | Adjust report detail within existing recipient, privacy and notification rules. |

The CLI rejects unknown settings, duplicate keys and invalid types. Policy guidance applies only to enabled work. Read the policy directly when context delivery is unavailable. Keep any stricter owner, host or project requirements.

With either staffing override, every `worker claim` needs a stable `--department` ID. Each department has its own cap excluding the coordinator. Resolve active legacy claims lacking a department before using named claims. Swarm claims also require `--staffing swarm --swarm-authorized` to acknowledge the owner's existing activation for that assignment. Each new claim defaults to Normal Work. A claim records a reservation and does not launch a worker.

Worker updates recheck the current cap, enabled roles, department, holds and registered worker acknowledgment. Stopping remains available when a worker cannot continue. For local `handoff ID`, concise reports keep worker identity and status while omitting claim details. Detailed reports add up to ten recent events for the requested scope. Neither choice sends messages.

## Enforce verification at completion

With managed Kanban and QA, `regression=slice` requires integrated or final evidence when closing a top-level slice. With `regression=milestone`, link the milestone first. Regression is due on the last open slice in that milestone. Record existing valid coverage for that card with [the evidence commands](EVIDENCE.md). QA determines whether the selected report covers full regression and accounts for skipped checks.

```sh
python -B .delivery-kit/runtime/kit.py card status S2 done --regression-evidence REPORT_ID
```

With `evidence=fresh`, reuse requires matching HEAD, environment and acceptance. For managed QA closure, pass `--evidence-id REPORT_ID` for each card. A due regression report can satisfy both requirements alone. The runtime verifies the selected card, report, artifacts and recorded inputs without rerunning tests. Verify any intended changes to input selection or settings with `evidence reuse` before closure. With QA disabled, keep the existing owner evidence route. With Kanban disabled, return direct task evidence to the owner. Neither mode enables a new verification stage.

## Review project instructions

```sh
python -B .delivery-kit/runtime/kit.py instructions audit
python -B .delivery-kit/runtime/kit.py instructions explain
python -B .delivery-kit/runtime/kit.py instructions reconcile --migrate
```

1. Check `effective` and `omitted`. Single-line declarations such as `TeamStaq report format = Markdown` use the first source in precedence order, from `AGENTS.override.md` to `AGENTS.md` to `AGENTS.software-delivery-kit.md`. Report language, report format and test command are the only recognized preferences. Conflicting gates or ambiguous declarations appear in `review` and block compiled instructions. Resolve these with the owner.
2. Inspect `semanticReview` locations and `duplicates` in the original Markdown. Topic and directive matches are leads. They can miss paraphrases or flag compatible constraints. Compare each actor, scope, trigger and required action against other instructions, the policy and enabled settings. Keep stricter requirements. Preserve unrelated decisions, examples and ambiguous wording. Resolve unresolved conflicts with the owner before affected work. A successful `verify` checks deterministic rules only.
3. Review `migration` before editing. Only exact repeated preference declarations within one project file qualify. The managed companion, free prose, gates and cross-file declarations remain intact. Plain `reconcile --apply` creates a local backup without editing Markdown. For approved cleanup, substitute the preview hash below. A changed source requires another preview.

```sh
python -B .delivery-kit/runtime/kit.py instructions reconcile --migrate --snapshot HASH --apply
python -B .delivery-kit/runtime/kit.py instructions verify
```

Use `instructions restore --snapshot HASH` to preview changed files. After checking for intervening edits, append `--apply` to restore backed-up files. Restore also backs up current instructions. It leaves newly added files alone. Keep backups private. Refresh the enabled context index after changes and review the resulting instructions.
