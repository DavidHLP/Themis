---
name: themis-pr-lifecycle
description: "Check or watch a PR, publish changes, handle review feedback, prepare for merge or merge when authorized. Skip standalone code review."
---

## Anti-patterns

Recreating a PR after a 404, switching identities on denial, reusing checks after conflict resolution or reporting a queued PR as merged.

## Steps

1. Confirm host, acting identity, repository, source, target and both commits. Check visibility and permissions read-only. Find the existing PR by branch pair. Reconcile uncertain writes with the remote before retrying.
2. For a status request, read checks, conflicts, reviews and blockers once. For monitoring, handle current status then use the platform watcher and its stop rules. Watching grants no write access.
3. Before publishing, verify the diff and destination. Reuse a matching PR and include evidence. Link issues for automatic closure only when resolved. Verify feedback on the current patch, distinguish flaky checks, prove fixes and confirm reply delivery before resolving discussions.
4. Preserve local work during conflicts and check both sides' intent. After an authorized update or relevant base change, recompute the candidate, rerun affected checks and recheck approvals. Stop here for preparation.
5. Merge only when authorized under the [delivery gates](../../rules/GIT.md#publication-and-merge). Atomically bind any externally checked head to the merge. For base-sensitive checks, also ensure the candidate cannot change unchecked. Defer if those guarantees are missing.

## Verification

Read back the PR link, checked revision, target and resulting commit. Distinguish published, pending, ready, queued and merged. List unresolved blockers and decisions.
