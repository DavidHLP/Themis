# Workstation resource limits

Apply on the machine doing the work, including delegated, remote and daemon jobs. Run small reads, edits and lightweight checks directly. Before builds, suites, indexing or batch work, check for competing heavy activity and use one low-priority job per host. Set each runner and compute pool to one worker.

## Launch a CPU-only job

From the workload directory, run `"$THEMIS_ROOT/scripts/run-lim" --single-worker -- COMMAND [ARG ...]` with the trusted checkout's absolute path. Use only trusted, direct, noninteractive commands whose workers stay in the scope. Untrusted code needs separate isolation. Never treat a deferral as permission to run unbounded.

The [launcher](../scripts/run-lim) requires Linux, Python 3.9+, systemd 254+ with a user manager, cgroup v2, pressure and thermal readings, and Bubblewrap 0.8+ with unprivileged namespaces. Use outside `/run/user` on hosts matching the default thermal policy. If unavailable, use a genuinely light check or an authorized equivalent. Stop on reported lag and leave cooldown intact.

## Other executors

Require comparable controls where workers run. Hold the host slot through cleanup, verify effective limits and cancellation, and persist cooldown across invocations. Respect documented host limits. For the default policy use the [launcher budgets and stop conditions](../scripts/run-lim), including CPU affinity, memory reserve, swap-out, pressure, package sensors and throttle counters. Defer when controls or readings cannot be verified.

GPU-heavy compute needs explicit authorization. On a shared GPU leave at least half of memory and compute available. If either cap is unavailable, use a bounded alternative or obtain approval for that specific uncapped run. Preserve normal desktop acceleration.
