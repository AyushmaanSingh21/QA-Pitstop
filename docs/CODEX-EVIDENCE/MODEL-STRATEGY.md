# Model and reasoning-effort discipline

The project-matched [session metadata](sessions/SUMMARY.md) records `gpt-6.2-astra` with low, medium and high effort and `gpt-6.2-sol` with low and medium effort. Counts are recorded contexts, not independent experiments. The logs include delegated work. The historical reason for each selection and stage-by-stage cost were not established.

For reproduction, shell commands, typed contracts, deterministic fixtures and test assertions supply the pass/fail evidence. The BYOK planner inside the product is separate from Codex used to build it. Tests with a scripted provider establish protocol behavior; they cannot measure hosted-model quality or spending.

| Matched user request followed by tool use | Recorded model | Effort |
|---|---|---|
| Architecture audit | gpt-6.2-astra | high |
| Desktop launch | gpt-6.2-sol | low |
| Desktop redesign | gpt-6.2-astra | high |
| Screenshot review | gpt-6.2-astra | high |
| Submission preparation | gpt-6.2-astra | medium |

Associations use turn context and the following user request. Historical reasons for selection were not logged. No controlled latency, token or cost comparison was run.
