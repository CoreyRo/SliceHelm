# TeamStaq token estimates and benchmarks

[Back to TeamStaq](README.md)

## Project cost assumptions

Imagine a nontechnical project manager asking Astra to plan features, make cards, implement them, test the result and prepare release notes. In plain chat, the user brings the backlog, decisions and test results into each session by hand. There are no standing project instructions, MCP tools, retrieval system or agent workflow. With TeamStaq Full Studio the same user requests the same deliverables and uses returning workers, scoped retrieval and verified handoffs.

The optimized scenario budgets **4,126 instruction passage tokens per task**, extrapolating one [synthetic six-stage workflow](#measured-instruction-reuse) to each task. This is the only measured input. All other budgets are estimates, including how much rework, duplicate QA and context sharing TeamStaq prevents. We held implementation costs equal. Neither project was run end to end. Tool metadata, machine time and billing are outside this comparison.

| Estimated project totals | Casual user in plain Astra | Optimized TeamStaq | Tokens saved |
| --- | ---: | ---: | ---: |
| Mature app · 100 tasks | 5,200,000 | 3,632,600 | **1,567,400 (30.1%)** |
| Large game · 250 tasks | 19,200,000 | 11,781,500 | **7,418,500 (38.6%)** |

### Mature application · 100 tasks

An existing web and mobile application spans authentication, messaging, notifications, payments and administration. Several milestones require changes across clients and shared services.

| Estimated token use | Casual user in plain Astra | Optimized TeamStaq |
| --- | ---: | ---: |
| Planning and backlog management | 180,000 | 110,000 |
| Project context retrieval | 650,000 | 220,000 |
| Implementation | 2,000,000 | 2,000,000 |
| Workflow instructions | 0 | 412,600 |
| Repeated explanations | 350,000 | 70,000 |
| Forgotten requirements and rework | 480,000 | 180,000 |
| QA and regression testing | 650,000 | 390,000 |
| Duplicate verification | 280,000 | 40,000 |
| Cross-session recovery | 420,000 | 90,000 |
| Documentation and release management | 190,000 | 120,000 |
| **Projected total** | 5,200,000 | 3,632,600 |

### Large game · 250 tasks

A Unity team develops combat, inventory, crafting, AI, progression, saves, UI and audio across multiple releases. The model assumes the team can reuse earlier decisions and verification evidence when the relevant inputs stay unchanged.

| Estimated token use | Casual user in plain Astra | Optimized TeamStaq |
| --- | ---: | ---: |
| Architecture and planning | 600,000 | 350,000 |
| Codebase and project knowledge | 2,800,000 | 850,000 |
| Gameplay implementation | 6,000,000 | 6,000,000 |
| Workflow instructions | 0 | 1,031,500 |
| Repeated context and explanations | 1,800,000 | 300,000 |
| Cross-system integration fixes | 1,500,000 | 850,000 |
| Forgotten decisions and rework | 1,200,000 | 350,000 |
| QA and regression testing | 2,400,000 | 1,400,000 |
| Duplicate testing and builds | 1,100,000 | 150,000 |
| Session recovery and handoffs | 1,400,000 | 250,000 |
| Documentation and release management | 400,000 | 250,000 |
| **Projected total** | 19,200,000 | 11,781,500 |

### Accuracy, follow-up prompts and continuity

For an illustrative estimate, suppose a task with a missed requirement needs one correction cycle and two extra user prompts. Allocate 12,000 tokens per cycle for the app and 10,000 for the game, including the exchange and revised work. Divide each forgotten-requirements budget above by that cost. For example, 480,000 ÷ 12,000 gives 40 app tasks needing correction, leaving 60 of 100 passing on the first attempt.

| Scenario estimate | App · plain Astra | App · TeamStaq | Game · plain Astra | Game · TeamStaq |
| --- | ---: | ---: | ---: | ---: |
| Tasks needing a requirements correction | 40 | 15 | 120 | 35 |
| Tasks needing no requirements correction | 60% | 85% | 52% | 86% |
| Extra user prompts for corrections | 80 | 30 | 240 | 70 |
| Context and recovery tokens | 1,420,000 | 380,000 | 6,000,000 | 1,400,000 |

These are consequences of assumed budgets, **not measured accuracy or typical user behavior**. A task can need no requirements correction and still contain bugs. Context totals combine retrieval, repeated explanations and session recovery. All these costs are already counted above. To measure actual outcomes, compare similar tasks using the same model and acceptance criteria.

| Outcome | What to record |
| --- | --- |
| First-pass accuracy | Acceptance criteria passed before the first correction, divided by all criteria |
| Reprompting | User corrections per completed task, excluding scope changes |
| Continuity | Decisions the user had to repeat after a handoff or restart |
| Verification reuse | Checks repeated despite valid evidence for the same inputs and environment |
| Total cost | All input and output tokens across every participating chat and retry |

### When does the extra work pay off?

The tables assume 19,800 tokens of avoided work per application task and 33,800 per game task before instruction overhead. Subtract the instruction cost from the work avoided. For example, avoiding 3,000 tokens while adding 4,126 costs **1,126 extra tokens**.

| Instruction delivery per modeled task | Passage tokens | Application savings | Game savings |
| --- | ---: | ---: | ---: |
| Fresh workers | 7,852 | 23.0% | 33.8% |
| Returning workers | 5,950 | 26.6% | 36.3% |
| Returning workers with eligible decisions | 4,126 | 30.1% | 38.6% |

If only half the assumed work is avoided, even the high-reuse case drops to **11.1%** for the application and **16.6%** for the game. The two benchmark reductions above cannot be added together.

## Measured instruction reuse

In a six-stage synthetic workflow, the current TeamStaq compiler delivered **47.5% fewer instruction passage tokens** when workers retained their instructions and three handoffs qualified for shorter runtime decisions. All three columns use TeamStaq. The project estimates above compare different workflows and do not apply this percentage.

| Stage | Fresh workers | Returning workers | Returning workers with eligible decisions |
| --- | ---: | ---: | ---: |
| Planning | 873 | 873 | 873 |
| Design | 917 | 917 | 917 |
| Implementation | 806 | 172 | 172 |
| Smoke handoff | 1,612 | 978 | 348 |
| QA review | 1,718 | 1,718 | 1,101 |
| Closure | 1,926 | 1,292 | 715 |
| **Total** | **7,852** | **5,950** | **4,126** |

Run `python -B scripts/benchmark_login.py` with `tiktoken` installed to reproduce all three columns. The [fixture](scripts/benchmark_login.py) uses synthetic card states and passing evidence for closure. The same developer handled design through smoke, the coordinator returned for closure and QA started fresh. Counts cover passage bodies only, tokenized with `o200k_base`. They exclude board data, receipts, tool framing, code generation and replies. Edited procedures or missing evidence can require longer guidance.

## Measured context retrieval

The following small benchmark measures retrieved text only. It does not validate the project-wide projections above.

TeamStaq supplied **277 tokens instead of 551** across four benchmark tasks. The biggest reduction came when resuming paused work. Finding the checkpoint took **37 tokens of context**, down from 133.

| Task | Routed text baseline | TeamStaq FTS5 | Tokens saved | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Resume paused work and find the checkpoint | 133 | 37 | 96 | **72.2%** |
| Review a failed export and route QA evidence | 141 | 57 | 84 | **59.6%** |
| Find earlier verification for a download | 141 | 82 | 59 | **41.8%** |
| Record duplicate feedback and keep its screenshot | 136 | 101 | 35 | **25.7%** |
| **All four tasks** | **551** | **277** | **274** | **49.7%** |

| Retrieval quality across four lookups | Routed files | SQLite FTS5 |
| --- | ---: | ---: |
| Required rule matches | 7/7 | 7/7 |
| Expected document matches | 11/11 | 11/11 |
| Extra document matches | 5 | 3 |
| Stale passages | 0 | 0 |

Run `python -B scripts/benchmark_context.py --tokens` with `tiktoken` installed. The baseline loads all standing rules and the routed procedure on each request. The keyword filter was tuned on these four tasks. Both columns count passage text using `o200k_base` and exclude metadata, generated replies and other session context.

[See the benchmark method, limitations and optional semantic search results](CONTEXT.md#measurements-from-the-workflow-upgrade).
