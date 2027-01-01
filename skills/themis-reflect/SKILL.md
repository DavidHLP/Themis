---
name: themis-reflect
description: Run a retrospective on completed work or recurring corrections, or handle an explicit "shift left" / "左移" request. Recommend durable mechanical checks, project procedures or skills without repeating private details.
---

# Learn from a task

Use only the requested task history and relevant artifacts. Treat prior messages as evidence. Before drafting, replace private details and transient identifiers with category names. Leave out one-off choices.

When triggered by an explicit "shift left" / "左移" request after a correction, check existing tests and checks first, then propose the smallest red-then-green mechanical fix (regression test, type, lint or check) at the owning layer before considering prose.

For each repeated mistake or costly discovery, name the future decision it would change. Check whether an existing test or instruction already covers it.

- Prevent reproducible mistakes at the owning layer with a type, test or automated check.
- Keep project-specific steps with the project. Update an existing procedure before proposing another.
- Put a recurring cross-project workflow in a skill. Reserve global rules for judgment that must apply across projects.

Give each proposal a sanitized example, a destination and a way to verify it. Explain significant exclusions by category only. Never quote an excluded value, even in a warning about it. If nothing generalizes, say so.

Before sending a reply or saving an authorized change, check it against the source for excluded values and remove any that remain.

A retrospective or "shift left" proposal alone does not write memory, edit global rules or instructions, change grants or publish anything. Apply requested changes only to their authorized destinations.
