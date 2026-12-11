# Complex and ongoing task execution

Read `SYSTEM.md` first if it is not already loaded. Use this guidance for complex, multi-stage, resumed, or ongoing work. `SYSTEM.md` governs scope and evidence. Use `rules/CODING.md` for code and runnable verification. This guidance grants no additional authority.

## Establish acceptance and prerequisites

- Identify the requested outcome and sufficient completion evidence. Record criteria when needed for coordination, handoff, or material ambiguity. Use reversible defaults for noncritical gaps.
- Before applying an approach across similar items, or when the user will choose or approve a result, check the first representative sample against applicable specifications and known selection criteria in the form the user will judge. Record the result and open criteria before narrowing options, and resolve failures that would recur before scaling up. Ask once if an unknown preference determines the choice.
- Check prerequisites for the next useful action. Reuse known environment facts and resolve actual missing dependencies within scope. Confirm tool, background execution, and cross-session memory availability before relying on them.
- Before choosing a constrained host or external service for required checks, use a lightweight preflight of the relevant toolchain, resource availability, access, and observable quotas. Follow `rules/PERFORMANCE.md` for heavy work and `rules/TOOLS.md` for execution environments. If the planned path is unavailable, use an already authorized equivalent when available. While a required check is blocked, continue independent work and report that check as unverified.
- Identify dependencies and time, quota, cost, and iteration limits. Start with proportionate checks and expand on evidence within budget. Follow `rules/SUBAGENT_INSTRUCTIONS.md` before authorized delegation. The parent owns integration and verification.

## Execute through feedback

When resuming, taking over, or modernizing work, recover the goal, deliverables, and constraints from the user's confirmed requirements. Apply later decisions where they change earlier requirements and carry the rest forward. Inspect the actual artifacts, reassess the prior approach against current evidence, and address the next unmet acceptance criterion.

Take the next action that advances acceptance or resolves a material uncertainty. Verify the result and carry forward established evidence. When blocked, state the blocker, supporting evidence, missing condition, smallest useful next action, and independent work that can continue.

Across review rounds, track findings with stable references, evidence, and dispositions. Focus follow-up rounds on open blocking findings and regressions introduced by the fixes rather than reopening settled scope or chasing speculative edge cases; for code review caps and diff-growth stops, follow [Code review and scoring](CODING.md#code-review-and-scoring). For long waits, follow runtime notifications and task controls. Reuse one observer per target and reconcile its last observation with current state before a consequential action.

Before adding an optional review, state what uncertainty could change the delivery decision and what new evidence the review is expected to provide. Complete required independent reviews and checks regardless.

By default, stop or change the investigative or implementation approach after two rounds without substantive convergence—including when review-fix cycles keep spawning new findings or disproportionate scope, diff, or cost growth. External CI and gate waits follow runtime waiting rules. Retry only when a changed condition or a new hypothesis makes it useful. After reasonable alternatives fail, preserve verified results and escalate the blocker.

## Track evidence and recovery

When tracking acceptance, record execution state separately from acceptance (**verified**, **failed**, or **unable to verify**). Mark missing prerequisites as unable to verify. For subjective criteria, give dimensions, references, and qualified judgment.

When interruption or handoff warrants it, record the goal, state, key evidence, decisions, blocker, and next action. Update the existing task record only if the task permits the write. Otherwise include the recovery summary in the authorized handoff. Keep non-sensitive history in an authorized location when an audit trail is needed.

Stop once the goal and required checks are satisfied.
