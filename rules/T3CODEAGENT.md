# T3 Code task routing

Before taking task actions, read `SYSTEM.md` from the checkout containing this file unless it is already in context, and follow its conditional loading rules.

The foreground agent handles user interaction, implements directly by default, and owns integration and acceptance. Use the delegation criteria and reasoning ceiling in [SYSTEM.md](../SYSTEM.md). Honor explicit assignments within their scope. A child completes its assigned work within its own authority and the runtime's nesting rules.

## Select the route

- Follow [SUBAGENT_INSTRUCTIONS.md](SUBAGENT_INSTRUCTIONS.md) for model selection and effective settings. Use native delegation for compatible same-provider work and `delegate_task` for cross-provider work, background work, managed checkouts, or an explicitly requested T3 route, subject to the active runtime's controls.
- For `delegate_task`, use the live catalog and pass the selected provider, model, and supported option IDs in `target.providerInstanceId`, `target.model`, and `target.options`. Check the effective reasoning setting, including inherited and default values, against SYSTEM.md before launch.

## Handoff and delivery

- `delegate_task` does not inherit parent history and may run on a provider or runtime that does not load the parent's global instruction files. Provide a self-contained brief following [SUBAGENT_INSTRUCTIONS.md](SUBAGENT_INSTRUCTIONS.md) with only the context, bounds, and limits needed for the assignment. Preserve exact wording, thread links, IDs, commands, and paths when they matter to the task and are authorized to share.
- Children return evidence, results, and questions to their parent. Use runtime notifications and the existing assignment record for follow-ups. The foreground agent resolves gaps, verifies the integrated result, and communicates with the user. It owns PR and CI watching within the task's authorization.
