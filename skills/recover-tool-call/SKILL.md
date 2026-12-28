---
name: recover-tool-call
description: "Recover from tool or API argument rejection, read limits, connection errors or a timeout with uncertain effects. Prefer a dedicated workflow when available."
---

## Anti-patterns

Guessing fields, changing identity after denial, retrying unchanged calls or assuming disconnection or an empty first listing means a write never happened.

## Steps

1. Inspect the current operation, required fields, types, resource identifiers and prerequisites. Correct the rejected fields. For a missing record, list within the same account and scope and check keys, permissions and pagination.
2. For oversized reads, narrow fields or ranges. Resume with the original cursor or offset only if the same result set supports it. For connection errors, make a minimal read-only probe. Respect permissions, certificate checks and retry limits.
3. If the request might have been accepted, check authoritative status by request ID or unique business key. Account for delayed visibility. Follow an active call with its handle and reuse confirmed results.
4. Retry only after confirming no effect and establishing that replay is safe, authorized and within budget. Reuse the original idempotency key when supported. Leave uncertain effects unresolved.

## Verification

Check the target, response type, pagination endpoint and final state. Verify the actual write and count its effects. Never replay a confirmed write.
