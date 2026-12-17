# Choosing a subagent

Honor explicit choices and [effort limits](../SYSTEM.md#model-use-and-delegation). Filter the tool's current catalog across providers by permissions, tools, input type, context and budget.

Exclude `gpt-6-luna`, `gpt-6.1-sol`, `gpt-6.2-sol`, `gpt-6.1-terra`, `gpt-6-astra`, `gpt-6.2-astra` and their aliases from automatic selection, retries and fallback.

Use these Claude Code routes when listed. Check the exact ID, since several aliases can point to the same model.

| Task | Claude Code model ID |
|---|---|
| Locate code, triage logs, fix a small bug | `group/deepseek-v4.1-flash[1m]` |
| Inspect screenshots, compare UI states, write focused UI tests | `group/glm-5.3-flash[1m]` |
| Trace dependencies across a large repo or reconcile long specifications | `group/kimi-k3.1-pro[1m]` |
| Break down a feature, implement it in stages and run tests | `group/minimax-m4[1m]` |
| Diagnose complex failures or independently review a patch against a rubric | `group/glm-5.4[1m]` |

Other eligible models remain available across providers.

- `gpt-6.3-astra` for debugging, cross-module refactors and design decisions.

Prefer stronger local evidence for the same task, then lower cost and latency. Check public benchmarks only on user request.

Report unavailable explicit choices without substitution. If optional delegation has no match, work locally when allowed. Verify the actual provider, agent, model and required output format before acceptance.
