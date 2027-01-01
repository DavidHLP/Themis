---
name: themis-arena
description: Compare independent solutions to the same brief or evaluate a candidate against a baseline in a controlled trial. Skip ordinary advice and review of a single patch or proposal.
---

# Compare candidates

Use existing candidates when available. Generate new candidates only when requested and permitted. Check [model availability](../../rules/SUBAGENTS.md) before promising a comparison. Report unavailable choices without silently replacing them.

Before measuring, [fix the baseline and criteria](../../rules/CODING.md#verification), including the minimum gain, hard requirements, tie rule and trial budget. Include the simplest low-complexity baseline by default, and bound each candidate's theoretical ceiling against the target gap (with denominator) before spending trial budget; drop or reframe candidates whose ceiling cannot clear the minimum gain. Give candidates the same brief and equivalent environments with independent outputs. Respect [host resource limits](../../rules/PERFORMANCE.md) across all attempts.

## Divergent prototyping (opt-in)

Use this phase only when the user explicitly asks to break out of defaults while exploring a new UI, layout or architecture. Exclude authorization, Git delivery, `run-lim` resource controls, security boundaries and data-safety domains.

First list the most common default designs to avoid, then build 3 distinct throwaway prototypes as far from those defaults and from each other as possible (for UI, optionally behind one local switcher for comparison). Return to the baseline, ceiling and gate evaluation above before selecting or refining any candidate.

## Trial execution and reporting

Run deterministic checks first. By default, run each case once per implementation, including the baseline. Honor explicit trial counts and retry limits. Otherwise repeat only to investigate observed variability or sample a noisy measurement. Apply the same repeat policy to every candidate and count failures and timeouts against the budget.

Record requested and observed settings, failed attempts, timeouts and material mismatches. For a blind trial, separate candidate identities and grading material from the released inputs. [Stop the affected trial](../../rules/TOOLS.md#delegation) if isolation or audit controls fail.

Verify the decisive evidence. Report the tradeoffs, uncertainty and recommendation. Allow a tie or no qualifying candidate. Selecting a result does not apply or publish it.
