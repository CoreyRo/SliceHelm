# Test and delivery evidence

- **Slice and revision** · [Parent key and tested revision or snapshot]
- **Environment and fixture** · [Build, runtime, test data, configuration]
- **Fingerprint** · [Source and fixture digests, configuration, environment, covered criteria, reused evidence, invalidated coverage]
- **PM verdict** · [Card ID, status and evidence link for cards and release notes]
- **Baseline** · [Pre-existing changes or failures that affect interpretation]

| Level and scenario | Command or reproduction steps | Expected | Observed / result | Evidence reference |
| --- | --- | --- | --- | --- |
| Department smoke | [Steps and fixes] | [Card acceptance] | [Result] | [Reusable evidence] |
| Quick card UAT | [Uncovered checks] | [Criteria] | [Verdict or gap] | [New or reused evidence] |
| Card code quality | [Review scope and checks] | [Relevant standard] | [Result] | [Review] |
| Integrated QA | [Workflow] | [User-visible outcome] | [Result] | [Observation] |
| Full regression after slice completion | [Command] | [Suite completion] | [Counts and status] | [Report] |
| Build verification at milestone completion only | [Command] | [Runnable target artifact] | [Result] | [Artifact] |
| User acceptance | [User workflow and acceptance role] | [Criteria] | [Accepted, changes requested, or pending] | [Decision] |

- **Gaps** · [Unverified behavior, skipped checks, or blockers]
