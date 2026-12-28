# Git delivery

Use `themis-issue-investigate` for issue triage or reported defect diagnosis and `themis-pr-lifecycle` for PR status, CI monitoring, review feedback or delivery. Skip the latter for standalone code review.

Before editing, locate the checkout for each target directory. Use the trusted [check-worktree](../scripts/check-worktree) with the directory as its argument when the root is unclear. In an isolated workspace pass `--boundary ROOT`. Only supply `--absent-before-sandbox DIR` for a canonical directory where the host verified that `.git` was absent before launch. The helper ignores only an empty read-only mount there.

- `worktree` — use `git -C` at the returned root. Confirm the repository, branch, HEAD (possibly unborn), existing changes, upstream and remote.
- `no_marker` — for loose files compare against the originals and run relevant checks. Do not initialize a repository to run the checklist.
- `unverified` — resolve the ambiguity, including explicit Git settings or damaged metadata. Preserve diagnostics.

Verify the account, owner, fork relationship and effective target before remote writes. Recheck after a rename, transfer or account change. Preserve user changes and stop overlapping writes if ownership is unclear.

## Issue triage

Reconcile timed-out creates with the authoritative tracker. Reuse all matching child issues, preserve native parent and blocker links, and separate PR references from automatic closures.

After each change, recompute the queue from open, agent-ready, unassigned issues with no outstanding blockers, missing information or human decisions. A reopened blocker blocks its dependents again. Only closing references on a merged PR resolve issues. For a hypothetical merge, include newly unblocked work without changing the tracker.

## AI assistance

Include the following sentence before the trailers in AI-assisted commits. It is optional in PRs and issues. Replace only `<Name>` with the output of `git config --get user.name` in the current repository. If the name is missing or blank, omit the sentence.

`<Name> defined the requirements, shaped the design, and made key decisions, while AI assisted with implementation and testing.`

Preserve all human credits and sign-offs. Never list AI as an author, co-author or signer.

## Commit message requirements

Review the full change including new files, run applicable checks and stage only explicit task paths or hunks. Exclude local records, credentials and unrelated changes. Preserve hooks and Git identity. Verify effective author, committer and signing authority before committing. Use `git commit --signoff` for the authorized human signer and inspect the resulting identities and final `Signed-off-by` trailer.

## Publication and merge

- Follow the user's delivery limits and the [authorization boundary](../SYSTEM.md#scope-and-authorization). For authorized full delivery, use a task branch, verify the push set and destination, update or open the appropriate PR, handle CI and reviews, then merge when eligible. Monitoring alone grants no merge authority.
- Reconcile divergence without losing unrelated work or rewriting shared history. Confirm the remote result. On a timeout, check for an existing effect before retrying. Reuse related issues and PRs. Only link an issue for automatic closure when the change resolves it.
- Match required checks and reviews to the actual merge candidate. Recheck after head or base changes and after landing prerequisites. Use automatic merge or a queue only if the platform enforces every gate through merge for that actor.
- For direct merge require current mergeability, checks and reviews. Bind the operation atomically to the checked head for any gate outside platform enforcement. For base-sensitive gates also require platform enforcement, an atomic base or candidate match, or evidence that base movement cannot invalidate the result. Defer if guarantees are missing.
- Distinguish local, pushed, pending and merged states. Confirm the actual merge and resulting commit. Never fabricate approval or weaken checks.
