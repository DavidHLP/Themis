# Choosing a subagent

Honor explicit choices and [effort limits](../SYSTEM.md#model-use-and-delegation). Filter the tool's current catalog across providers by permissions, tools, input type, context and budget.

Exclude `gpt-6-luna`, `gpt-6.1-sol`, `gpt-6.2-sol`, `gpt-6.1-terra`, `gpt-6-astra`, `gpt-6.2-astra` and their aliases from automatic selection, retries and fallback.

Check exact IDs and aliases. For automatic selection, prefer reliable local results on similar tasks over these suggestions. For comparable capabilities, favor lower cost and latency. Check public benchmarks only on user request.

| Task | Claude Code model ID |
|---|---|
| Locate code, triage logs, fix a small bug | `group/deepseek-v4.1-flash[1m]` |
| Inspect screenshots, compare UI states, write focused UI tests | `group/glm-5.3-flash[1m]` |
| Trace dependencies across a large repo or reconcile long specifications | `group/kimi-k3.1-pro[1m]` |
| Break down a feature, implement it in stages and run tests | `group/minimax-m4[1m]` |
| Diagnose complex failures or independently review a patch against a rubric | `group/glm-5.4[1m]` |

Other eligible models remain available across providers.

- `gpt-6.3-astra` for debugging, cross-module refactors and design decisions.

Report unavailable explicit choices without substitution. If no candidate qualifies, take over only when delegation is optional and local work is allowed. Otherwise defer the affected work and report why.

Before acceptance, verify the actual provider, agent, model and required output format.
