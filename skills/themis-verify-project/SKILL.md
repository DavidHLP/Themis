---
name: themis-verify-project
description: Build, maintain or run a repeatable acceptance procedure for a real app, CLI, service or library. Skip routine test commands.
---

# Verify a project

Identify the requested user journey, revision and environment. Look for a project verification skill, existing tests and documented commands first. Trace the shortest real path from the user's action to an observable result.

For each requested path, check prerequisites and readiness, drive the actual entry point and compare expected and observed effects. Include recovery where it matters. For a UI, apply the [interaction safeguards](../../rules/DESIGN.md). Use isolated test data and verify any dry run actually avoids unintended effects.

Keep a redacted evidence reference for each result. Distinguish product failure, stale instructions, broken setup and untested paths. Clean up only resources created for this run, preserving the evidence.

Only save a procedure when asked to create or update one. Extend the project's existing checks or guide first. If a project skill is useful, name it for the project and include launch, readiness, actions, expected effects and teardown. Replay a documented journey from a clean start before calling it usable. Never weaken an expectation to match a regression.
