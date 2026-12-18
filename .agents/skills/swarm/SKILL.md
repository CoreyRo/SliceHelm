---
name: swarm
description: Coordinate explicitly requested parallel execution for a bounded software assignment with independent workers and shared resources.
---

# Swarm

Reuse workers where practical. Give only role-specific instructions, excerpts and acceptance criteria initially. Retrieve more on demand without inheriting whole conversations. After assignment send only changed requirements, dependencies, blockers and decisions. Never resend unchanged context or a whole packet. Use completion events without polling, staffing summaries or procedural boilerplate.

Before assigning work, follow [PM intake and department routing](../department-delegation/SKILL.md). Wait for PM card IDs. PM never tests.

Use only when the user requests Swarm or explicitly opts into equivalent parallel coordination for the current assignment. Gather the approved scope, expected outputs, dependencies, concurrency limit, and available resources. Prior authorizations expire with their assignment.

1. Before launching, confirm usable host capacity and active allocations, count independently ready assignments, and verify prerequisites, access, ownership, and resource limits. Split ready work by output and exclusive write paths. Keep prerequisite work serial. Schedule one owner for each shared environment, test database, costly compute resource, or build lane that cannot safely support concurrent use.
2. Use all seven worker slots when at least seven useful independent tasks are ready and capacity permits. Use a higher limit only when explicitly approved. Use fewer slots when there is less ready work, lower available capacity, or stricter instructions. Keep dependent work serial and avoid creating work to fill slots. Give each worker a bounded assignment, acceptance checks, reporting expectations, and stopping conditions. Keep allocation and reassignment with the coordinator.
3. Keep a current view of owner, scope, state, dependencies, and claimed resources. Update it when a worker starts, changes state, encounters a blocker, or releases ownership. Keep that view in the approved local records or the enabled dashboard. Confirm a stale claim with its owner before reallocating.
4. Integrate outputs in dependency order, assign one QA owner per integrated scope, and release all workers and resources at closure. Share the [QA handoff](../department-delegation/SKILL.md) across departments and on resume. Never allocate spare workers to repeat settled tests, review or status reads. Send affected checks to the owner. If parallel capacity is unavailable, report the limit and use a scoped serial plan.

For `EXPORT-01`, once the request and response contract is stable, one worker may own the download control and another the endpoint. They reserve the shared test environment for integrated verification after both changes are ready.

[Worker capacity and Codex setup](https://github.com/CoreyRo/SliceHelm/blob/main/CAPACITY.md)
