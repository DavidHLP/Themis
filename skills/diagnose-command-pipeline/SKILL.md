---
name: diagnose-command-pipeline
description: "Diagnose quoting, argument, empty-input, missing-key and type errors in shell pipelines, inline scripts and CLI output. Recover truncated input before parsing."
---

## Anti-patterns

Mixing diagnostics into data, nesting shell interpolation, competing for stdin with both script and input, or checking only the final exit code.

## Steps

1. Start with existing receipts. Check exit status and stderr separately for the producer, transformer and consumer. Consult the installed command's help. Distinguish no match, execution failure and a valid empty result. If a wrapper fell back, check the actual command outcome.
2. If the producer already wrote data, reuse its receipt or read the result back without repeating the write. Pass variables as arguments or data, separate script input from data input and check syntax before execution.
3. Inspect encoding, top-level type, keys and pagination on a redacted sample. Distinguish one JSON document, newline-delimited JSON, text error pages and incomplete responses. Report missing required fields at the failing stage.
4. Check for partial downstream writes before resuming at the first failed stage that can safely be retried.

## Verification

Exercise normal input, valid empty input, missing fields, truncated data and a nonzero producer exit. Check row counts, error propagation and absence of missing or duplicate downstream writes.
