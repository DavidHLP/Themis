---
name: themis-issue-investigate
description: Find issues worth taking, check for active work or duplicates, or reproduce and diagnose a reported defect on a specified revision.
---

# Investigate an issue

Stop at the requested outcome. Investigation alone leaves the tracker and source unchanged.

## Select work

Check current ownership, recent discussion, related issues, linked PRs and blockers against the [triage rules](../../rules/GIT.md#issue-triage). An unassigned issue can have an active fix. Distinguish a mention from a closing reference. Return a shortlist with evidence for inclusion and any missing decisions.

## Reproduce and diagnose

Resolve the requested revision, or the current default branch when unspecified, to a commit. Match the reported environment and caller. Preserve the user's working state and isolate untrusted code. If the requested environment is unavailable, disclose any substitute and leave the original requirement open.

Record the revision, environment, minimal input, command, expected result, observed result and exit status. Separate a reproduced defect, a completed run without reproduction and a blocked run.

For diagnosis, trace the failing input to the first broken contract and test the explanation against a working case. If a fix is requested, carry the fixture into [regression testing](../../rules/CODING.md#verification) and repeat the original reproduction.
