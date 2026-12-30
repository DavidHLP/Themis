---
name: codebase-memory
description: "Use the code graph to explore architecture, dependencies, callers, dead code or change impact, and diagnose index, regex, symbol or coverage errors."
---

## Anti-patterns

Using another checkout's graph because its name matches. Treating an index error, invalid regex or empty first page as proof of no callers.

## Steps

1. Match the target worktree's full root across `list_projects` and check freshness with `index_status`; index if permitted, else inspect source directly and disclose limits.
2. Search with a short known symbol, escape regex literals, restore filters one at a time, and paginate to completion. Use literal code search for string literals.
3. Verify symbols and call directions (inbound, outbound, or both) against source snippets before making claims.
4. Run `check_index_coverage` on every evidence file (plus relevant scopes for negative/exhaustive claims) and inspect any stale, skipped, unknown or missed ranges in source.

## Verification

Verify one definition and one real call edge. Tier 1: provisional positive leads only. Tier 2: source-verified findings. Tier 3: current generation, full pagination and both directions where material. Before delegating, pass tier, project, generation, scope, symbols, paths, coverage gaps and source checks.
