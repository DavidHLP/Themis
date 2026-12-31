# Acceptance and recovery

Use `themis-verify-project` for acceptance, `themis-interrogate` for diff/PR/design review, `themis-arena` for comparisons, `themis-resume-work` for resumption and `webapp-testing` for local browser flow/focus/layout (not code reviews/routine tests).

Trace failing inputs end to end and fix the shared owner. Preserve validation, accessibility, integrity, error handling and compatibility. Put reproducible constraints in tests, types or checks.

## Verification

- Before optimizing or exploring, measure baseline and gap, bound each lever's share of the gap (with denominator), and reframe if low. Rejecting a simpler cut as risky needs usage/caller evidence or the cheapest bounded probe, not stale docs or long waits.
- Test bugs via the caller: fail as expected on unchanged code first, cover success and rejection, verify the entry point on the final revision, and pass only on matching output and exit status. Keep dry runs/read-only checks side-effect free.
- Before comparisons, fix baseline, metric, gain threshold, gates, tie rule and budget; match workloads, count failures and separate observation from causation.
- On resumption, recover decisions, check artifacts, reuse evidence only when conditions match and bind handoffs to the tested commit.

## Review

Verify reachable trigger, contract, evidence and impact. Separate speculation from blockers; waiving one objection never clears others (fix or waive each explicitly). Limit follow-ups to blockers/regressions, stop after two auto rounds unless extended, and report unresolved gates.
