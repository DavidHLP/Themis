---
name: themis-resume-work
description: "Report progress or resume a specific task after interruption, handoff, a disconnected stream or a stale thread handle."
---

## Anti-patterns

Using a task ID as a thread ID, treating a broken stream as a stopped job or replaying work from an outdated handoff.

## Steps

1. Limit history to the requested task. Recover the latest user decisions, cancellations and permissions. Distinguish the environment, parent and child threads, task ID and run ID.
2. Read missing pages from the last confirmed position. Check runtime and delivery status. Follow a live run through its existing handle. For a stale handle, find the run in the parent record. Do not send instructions to a finished run. Leave ambiguous matches unresolved and record when exhausted quota can recover.
3. Compare revisions, inputs, uncommitted changes, artifacts, issues, PRs and receipts where relevant. Skip confirmed effects. Recheck only evidence invalidated by changed conditions. Stop here for a status request.

## Verification

Report the last confirmed result, changes since then, open decisions and next action. For a continuation request, execute only remaining authorized work and verify that no job, commit or message was duplicated. A handoff grants no additional permissions.
