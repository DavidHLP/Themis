---
name: themis-issue-investigate
description: "Triage issues, reproduce a product defect or diagnose intermittent failures, out-of-order responses, timeouts and cancellation races."
---

## Anti-patterns

Using fixed sleeps to force a race, timing only the outer call or testing late cleanup only after the newer request has finished.

## Steps

1. For [triage](../../rules/GIT.md#issue-triage), check ownership, discussion, duplicates, linked fixes and blockers. Return evidence and open decisions without changing the tracker.
2. Pin the requested revision or resolve the default branch to a commit. Match environment, caller and minimal input. Isolate untrusted code and preserve local work. Disclose substitutes. Compare a working case and trace the first divergence.
3. For ordering bugs, pause old request A at a controlled barrier and start B for the same key. Release A while B is in flight and again in a separate trial after B finishes. Exercise A's success, failure, retry, cancellation and cleanup. Record which operation writes state or cancels B.
4. For timeouts, block queue acquisition, execution, exit and cleanup separately. Track the remaining budget against one deadline, cancellation propagation, actual exit and return of locks and slots.

## Verification

Record revision, environment, input, command, expected and observed effects and exit status. Distinguish reproduced, not reproduced and blocked. Investigation alone leaves source unchanged. For an authorized fix, first reproduce the expected failure on the old revision, then replay the original caller. Verify B survives, timely work succeeds, timeout leaves no resources behind and the next call completes.
