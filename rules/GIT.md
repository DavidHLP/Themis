# Git delivery

Use `themis-issue-investigate` for issue triage or defect diagnosis and `themis-pr-lifecycle` for PR status, CI, feedback or delivery (skip for standalone review).

Before editing, locate the checkout via [check-worktree](../scripts/check-worktree) when the root is unclear (see its `--help` for sandbox flags):

- `worktree` — use `git -C` at the returned root; confirm repository, branch, HEAD (possibly unborn), existing changes, upstream and remote.
- `no_marker` — compare loose files directly without invoking or initializing Git.
- `unverified` — resolve ambiguity (including Git env overrides or damaged metadata) before acting.

Verify account, owner, fork and target before remote writes; recheck after renames or transfers. Preserve user changes and stop overlapping writes when ownership is unclear.

## Issue triage

Reconcile timed-out creates with the authoritative tracker, reuse matching child issues, preserve native parent/blocker links and separate PR references from automatic closures. Recompute queues from open, agent-ready, unassigned, unblocked issues; a reopened blocker re-blocks dependents. Only closing references on a merged PR resolve issues; hypothetical merges never mutate the tracker.

## AI assistance and commits

Never list AI as an author, co-author or signer. Preserve human credits, hooks, identity and `git commit --signoff`. Stage only explicit task paths, excluding local records, credentials and unrelated changes. When including AI disclosure in commits (optional in PRs/issues), place this sentence before trailers with `<Name>` from `git config --get user.name` (omit if blank):

`<Name> defined the requirements, shaped the design, and made key decisions, while AI assisted with implementation and testing.`

## Publication and merge

- Follow delivery limits and [authorization boundaries](../SYSTEM.md#scope-and-authorization). For authorized full delivery, use a task branch, verify push destination, open/update the PR, resolve CI and reviews, then merge when eligible; monitoring grants no merge authority.
- Reconcile divergence without losing unrelated work or rewriting shared history; verify remote effects before retrying after timeouts.
- Match checks and reviews to the actual merge candidate and recheck after head or base changes. Use auto-merge/queues only when platform-enforced through merge for that actor.
- For direct merges, atomically bind externally checked heads and verify base-sensitive gates cannot be invalidated; defer if guarantees are missing. Confirm the actual merge commit and never weaken checks.
