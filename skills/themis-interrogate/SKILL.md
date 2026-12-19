---
name: themis-interrogate
description: Use for code review of a diff, patch, commit or pull request, or design review of a single proposal. Look for regressions, affected callers and counterexamples. Skip PR status checks, handling existing review feedback and ranking alternatives.
---

# Challenge a change

Pin the intent and the exact diff or proposal. Identify the assumption that makes the change safe. Follow relevant callers, persisted data and external contracts beyond the changed lines. For a proposal, identify the user path it would change.

Try the smallest representative counterexample within scope. Prefer a real run. Separate failures you can demonstrate from high-impact risks that still need a check. Explain what would settle each open risk.

When independent reviewers are requested and permitted, give them the same revision and intent. Verify their evidence yourself and group duplicate findings by cause. Apply the [review limits](../../rules/CODING.md#review).

Report the trigger, expected and actual behavior, evidence and impact of each finding in priority order. If nothing is confirmed, state what was checked and what remains unverified. Review alone ends without edits or public comments.
