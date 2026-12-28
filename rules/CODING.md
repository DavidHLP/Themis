# Acceptance and recovery

Use `themis-verify-project` for repeatable project acceptance, `themis-interrogate` for review of a single diff, PR or design, `themis-arena` for controlled comparisons and `themis-resume-work` for interrupted tasks.

Use `webapp-testing` for local browser checks of user flows, interaction failures, focus or responsive layout. Skip it for code-only reviews and routine test commands.

Trace the failing input from producer to consumer. Fix the shared owner so every caller benefits. Preserve validation, accessibility, data integrity, error handling and compatibility. Put reproducible constraints in tests, types or checks.

## Verification

- For bugs, test through the caller. First run the new regression on unchanged code. Verify the fixture reaches the defect and fails for the expected reason. Cover success and rejection. Verify shared behavior at the user's entry point on the final revision. Claim a pass only from matching output and exit status.
- For a comparison, fix the baseline, primary metric, gain threshold, gates, tie rule and trial budget before measuring. Compare equivalent workloads, count failed trials within their budget and distinguish observation from causal inference.
- On resumption, recover the user's latest decisions and check the actual artifacts. Reuse evidence only for matching content and conditions. Bind handoffs to the tested version. If blocked, preserve verified results and identify the missing evidence.

## Review

Verify a reachable trigger, contract, evidence and impact before acting on a finding. Separate speculation and preferences from blockers. Limit follow-ups to unresolved blockers and regressions introduced by fixes. Stop after two automated review and fix rounds unless explicitly extended, or earlier if scope or cost grows disproportionately. Report unresolved gates and the decision needed.
