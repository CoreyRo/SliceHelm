# Set up the kit

## Start with the project owner

Record the goal and boundaries in the [product brief](Templates/Product-Brief.md). Ask the owner to identify who can authorize scope, change the work tracker, review and merge changes, and publish a release. Record which sources are authoritative for each decision. One person can fill multiple roles.

| Role | Responsibility |
| --- | --- |
| Owner | Defines the outcome and authorizes scope and release decisions |
| Coordinator | Resolves dependencies, allocates authorized work, and checks evidence |
| Card owner | Implements and verifies the assigned scenario within its write scope |
| Reviewer | Reviews evidence and changes under the project's review rules |
| Acceptance owner | Exercises the integrated user workflow and records the result |

Required for this workflow are written scope, observable acceptance, an accountable owner, focused card checks, and integrated slice evidence before marking delivery complete. A work tracker, dashboard, parallel workers, and automation are optional. A Markdown list can serve as the tracker. Track only work the project owner explicitly requests. Record unsolicited discoveries in the current handoff as observations pending an owner decision.

## Establish the baseline

For a new project, create the smallest runnable project using its stack's documented setup. Record its entry point and an initial check with an observable result. For an existing project, read its instructions first. Locate its source, tests, build procedure, and current delivery process. Record the current revision or snapshot, pre-existing changes, and known check failures. Preserve existing work and update the template to fit the repository.

Run the project's documented install, launch, focused test, regression, and build procedures where available. Record commands and outcomes in [test and delivery evidence](Templates/Evidence.md). Mark missing procedures and skipped checks explicitly. Reuse the same commands when validating your first change.

## Install the documents

Copy [the project instructions template](Templates/AGENTS.md) to the project root as `AGENTS.md` if that filename is supported. For an existing instructions file, merge the applicable sections. Copy the product brief and any templates the team wants to maintain. Keep the kit and its relative links together if you copy the guides. Place optional skill files where your environment discovers them, or use them as ordinary documents.

Suggested layout for a new project. Adapt the documentation directory and retain existing source and test locations.

```text
project/
  AGENTS.md
  docs/
    Product-Brief.md
    delivery/
      Slice.md
      Evidence.md
      Pull-Request.md
      Retrospective.md
```

Fill in these placeholders with verified project commands. Text in angle brackets is a placeholder, not a command to run.

```text
<install command>
<local launch command>
<focused check command>
<full regression command>
<build command>
```

Begin with [one requested vertical slice](02-Delivery.md).
