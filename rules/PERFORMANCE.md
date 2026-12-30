# Workstation resource limits

Apply on the machine doing the work, including delegated, remote and daemon jobs. Run small reads, edits and lightweight checks directly. Before heavy builds, suites, indexing or batch work, check competing activity and run one low-priority, single-worker job per host.

## Launch a CPU-only job

From the workload directory, run [run-lim](../scripts/run-lim) (see `--help` for usage and host requirements). Use only trusted, direct, noninteractive commands whose workers stay in scope; untrusted code needs separate isolation. Never treat a deferral as permission to run unbounded. If the launcher is unavailable, use a light check or authorized equivalent. Stop on reported lag and leave cooldown intact.

## Other executors

Match the launcher's controls where workers run: hold the host slot through cleanup, verify limits and cancellation, and persist cooldown across runs. Defer when controls or readings cannot be verified, report deferred work separately from failures, and continue permitted lightweight checks.

GPU-heavy compute needs explicit authorization. On a shared GPU leave at least half of memory and compute free (otherwise use a bounded alternative or get approval) and preserve desktop acceleration.
