---
name: codebase-memory
description: "Use the code graph to explore architecture, dependencies, callers, dead code or change impact, and diagnose index, regex, symbol or coverage errors."
---

## Anti-patterns

Using another checkout's graph because its name matches. Treating an index error, invalid pattern or empty first page as evidence of no callers.

## Steps

1. Resolve the target worktree root. Page through `list_projects` and match the full root. Use the returned project ID or supported absolute root. Check generation and freshness with `index_status`. If no index exists, run `index_repository` when permitted. Otherwise inspect source directly and state the limits.
2. Inspect `get_graph_schema` or use `get_architecture` for an overview. Try `search_graph` with a known short name, escape literal regex characters and restore filters one at a time. Use `search_code` for literals.
3. Pass the returned qualified name to `get_code_snippet` and the exact symbol to `trace_path`. Trace inbound for callers, outbound for dependencies and both for cross-service impact. Use `query_graph` for actual edges and multi-hop paths, and `detect_changes` for diff impact. Follow pagination to the end of the relevant results.
4. At every tier, call `check_index_coverage` for every evidence file. Include scopes for negative or exhaustive claims. Read missing ranges and inspect stale, skipped or unknown scopes directly.

## Verification

Check a known definition and one real call edge. Tier 1 reports provisional positive leads only. Tier 2 defaults to source-verified findings. Tier 3 requires a current generation, all relevant pages and both directions where material. Before delegation, pass the tier, project, generation, scope, queries, pagination, symbols, paths, traces, gaps and source checks.
