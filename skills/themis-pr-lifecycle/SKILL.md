---
name: themis-pr-lifecycle
description: Open or update a pull request, check status, watch CI, handle review feedback, prepare for merge or merge when requested. Skip standalone code review.
---

# Manage a pull request

Resolve the repository, source branch, target branch and current head. Reuse the matching PR. Check remote state before retrying an uncertain write. Apply [Git delivery](../../rules/GIT.md) to every change.

Select only the requested actions. These are separate endpoints.

- **Check.** Read the current checks, conflicts, outstanding reviews and blockers once.
- **Watch.** Handle current status first, then use the host's PR watcher. Follow its wake and stop rules. Monitoring alone leaves the branch, comments and reviews unchanged.
- **Open or update.** Verify the diff and destination before publishing. Lead with the problem, explain the fix and include evidence. Link the issue for closure only when resolved by the change.
- **Handle feedback.** Verify each claim on the current patch. Separate regressions from flaky checks. Prove authorized fixes before pushing. Keep draft replies local and confirm delivery before resolving a discussion.
- **Prepare.** Recheck the actual merge candidate after head or relevant base changes. Report stale checks and outstanding human decisions. Stop before merging.
- **Merge.** Only when requested and authorized, apply the [merge conditions](../../rules/GIT.md#publication-and-merge) and confirm the resulting commit.

Report the PR link, checked revision, actions taken, blockers and remaining decision. Distinguish ready, queued and merged.
