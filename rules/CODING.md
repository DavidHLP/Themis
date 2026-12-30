# Acceptance and recovery

Use `themis-verify-project` for repeatable project acceptance, `themis-interrogate` for single diff/PR/design review, `themis-arena` for controlled comparisons and `themis-resume-work` for interrupted tasks. Use `webapp-testing` for local browser flow, focus or layout checks; skip it for code-only reviews and routine tests.

Trace failing inputs from producer to consumer and fix the shared owner. Preserve validation, accessibility, data integrity, error handling and compatibility. Put reproducible constraints in tests, types or checks rather than prose.

## Verification

- Test bugs through the caller: verify the regression fails for the expected reason on unchanged code first, cover success and rejection, verify the user's entry point on the final revision, and claim a pass only from matching output and exit status.
- Keep dry runs and read-only checks free of side effects.
- Before comparisons, fix baseline, primary metric, gain threshold, gates, tie rule and trial budget; compare equivalent workloads, count failed trials in budget and separate observation from causal claims.
- On resumption, recover latest decisions, check actual artifacts, reuse evidence only under matching conditions and bind handoffs to the tested revision.

## Review

Verify a reachable trigger, contract, evidence and impact before acting on a finding. Separate speculation from blockers, limit follow-ups to blockers and fix regressions, stop after two automated review/fix rounds unless extended, and report unresolved gates.
