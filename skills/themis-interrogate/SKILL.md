---
name: themis-interrogate
description: "Review a single diff, commit, PR or design for regressions, especially field, default, cache and persistence changes. Skip PR status, feedback handling and ranking alternatives."
---

## Anti-patterns

Testing only normal values, collapsing missing, null, zero and false through truthiness, bundling speculative or stale-doc objections with verified blockers as equal gates, or rejecting simpler cuts on unverified fear.

## Steps

1. Pin the intent, exact patch or proposal and the assumption that makes it safe. Trace real callers and enforced contracts beyond the diff, separating live consumers from unverified or stale documentation. For a design, identify the user journey that would change.
2. Try the smallest counterexample that can disprove the assumption. For changed fields, choose relevant cases from omission, explicit null, empty collections, zero, false, wrong types and normal values.
3. For stored data, follow writes, serialization, storage and reads. Use an isolated copy to read an old record, write it back and reread it. Check live read paths, concurrent maintenance (such as compaction or cleanup), old clients, preserved preferences, defaults and rejection of invalid data.
4. When independent review is requested and permitted, use the same revision and intent. Verify evidence, group duplicate causes and apply the [review limits](../../rules/CODING.md#review).

## Verification

Prioritize findings by impact. Give the trigger, expected and actual behavior, evidence and effect. Separate demonstrated failures from open risks and name the cheapest bounded check (including a usage or read-frequency probe) that would settle each. Waiving or dismissing one objection never clears other unresolved blockers. If none are confirmed, report coverage and gaps. Review alone makes no edits or public comments.
