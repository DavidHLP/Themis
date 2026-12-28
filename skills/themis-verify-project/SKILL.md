---
name: themis-verify-project
description: "Build or run a repeatable acceptance check through a real app, service, CLI or library entry point, including setup, artifact and resource blockers. Skip routine test commands."
---

## Anti-patterns

Trusting the current directory, interpreter or a running process without checking its version. Counting deferred launches as failed tests or an open port and zero collected tests as a pass.

## Steps

1. Trace the requested journey to the executable and loaded artifact. Check revision, working directory, runtime and dependencies against the project's verification guide, lockfile and CI setup. Run a minimal import or startup check.
2. Use the host's resource controls. On nonzero exit, check launcher diagnostics, whether the child started and the last completed check. An exit code alone cannot identify a deferral. Wait for contention to clear. After interruption, check surviving processes and partial writes before resuming under the same limits.
3. Use isolated data, wait for application readiness and exercise the real entry point. Check test discovery, execution and observable effects. Test recovery where relevant and confirm dry runs cause no unintended writes. Apply [UI safeguards](../../rules/DESIGN.md) to interactive flows.
4. Keep redacted evidence. Remove only resources created by this run. Save a procedure only when requested, extending the existing project guide or checks first.

## Verification

Replay from a clean start. Match the revision, command, test count, exit status and user-visible result to the original expectation. Report deferred, interrupted, setup failure, product failure, pass and untested paths separately.
