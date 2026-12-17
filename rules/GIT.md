# Git delivery

Confirm the actual repository, worktree, branch, HEAD, existing changes, upstream and remote before edits. Verify the account, owner, fork relationship and effective target before remote writes. Recheck after a rename, transfer or account change. Preserve user changes and stop overlapping writes if ownership is unclear.

## Issue triage

Reconcile timed-out creates with the authoritative tracker. Reuse all matching child issues, preserve native parent and blocker links, and separate PR references from automatic closures.

After each change, recompute the queue from open, agent-ready, unassigned issues with no outstanding blockers, missing information or human decisions. A reopened blocker blocks its dependents again. Only closing references on a merged PR resolve issues. For a hypothetical merge, include newly unblocked work without changing the tracker.

## AI assistance

AI disclosures in PRs, issues and commits are optional. In the same note, name the human contributors and their work first, then describe what AI actually contributed. Never credit AI alone.

Use `git config --get user.name` for the responsible person's name. If you cannot verify the identity or contributions, omit the disclosure. Preserve all human credits and sign-offs. In commits, put the disclosure before the trailers.

## Commit message requirements

Review the full change including new files, run applicable checks and stage only explicit task paths or hunks. Exclude local records, credentials and unrelated changes. Preserve hooks and Git identity. Verify effective author, committer and signing authority before committing. Use `git commit --signoff` for the authorized human signer and inspect the resulting identities and final `Signed-off-by` trailer.

## Publication and merge

- Follow the user's delivery limits and the [authorization boundary](../SYSTEM.md#scope-and-authorization). For authorized full delivery, use a task branch, verify the push set and destination, update or open the appropriate PR, handle CI and reviews, then merge when eligible. Monitoring alone grants no merge authority.
- Reconcile divergence without losing unrelated work or rewriting shared history. Confirm the remote result. On a timeout, check for an existing effect before retrying. Reuse related issues and PRs. Only link an issue for automatic closure when the change resolves it.
- Match required checks and reviews to the actual merge candidate. Recheck after head or base changes and after landing prerequisites. Use automatic merge or a queue only if the platform enforces every gate through merge for that actor.
- For direct merge require current mergeability, checks and reviews. Bind the operation atomically to the checked head for any gate outside platform enforcement. For base-sensitive gates also require platform enforcement, an atomic base or candidate match, or evidence that base movement cannot invalidate the result. Defer if guarantees are missing.
- Distinguish local, pushed, pending and merged states. Confirm the actual merge and resulting commit. Never fabricate approval or weaken checks.
