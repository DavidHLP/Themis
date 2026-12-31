from contextlib import ExitStack
import errno
import fcntl
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import ANY, MagicMock, patch


launcher = Path(__file__).resolve().parents[1] / "scripts" / "run-lim"
loader = importlib.machinery.SourceFileLoader("run_lim", str(launcher))
run_lim = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(run_lim)


class BudgetTests(unittest.TestCase):
    def test_memory_preserves_reserve_and_rounds_down(self):
        gib = run_lim.GIB
        self.assertEqual(run_lim.budgets(10 * gib, 3 * gib + 1), (2 * gib, gib))
        self.assertEqual(run_lim.budgets(16 * gib, 12 * gib)[1], 6 * gib)
        self.assertEqual(run_lim.budgets(16 * gib, 8 * gib)[1], 4 * gib)
        self.assertLess(run_lim.budgets(16 * gib, 3 * gib)[1], run_lim.STEP)

    def test_cpu_cap_uses_available_affinity(self):
        with patch.object(run_lim.os, "sched_getaffinity", return_value={2, 3}):
            self.assertEqual(run_lim.quota_percent(), 50)
        with patch.object(run_lim.os, "sched_getaffinity", return_value=set(range(20))):
            self.assertEqual(run_lim.quota_percent(), 200)


class CompatibilityTests(unittest.TestCase):
    def test_launcher_requests_the_pre_rename_systemd_scope(self):
        proc_files = {
            Path("/proc/meminfo"): "MemTotal: 8388608 kB\nMemAvailable: 6291456 kB\n",
            Path("/proc/pressure/cpu"): "some avg10=0.00\n",
            Path("/proc/pressure/memory"): "some avg10=0.00\n",
            Path("/proc/vmstat"): "pswpin 0\npswpout 0\n",
        }
        with ExitStack() as stack:
            stack.enter_context(patch.object(os, "geteuid", return_value=1000))
            stack.enter_context(patch.object(os, "access", return_value=True))
            stack.enter_context(patch.object(os, "sched_getaffinity", return_value={0, 1, 2, 3}))
            stack.enter_context(patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1)))
            stack.enter_context(patch.object(
                Path, "read_text", autospec=True, side_effect=lambda path, **_: proc_files[path]
            ))
            execute = stack.enter_context(patch.object(run_lim, "run_scope"))

            run_lim.main(["--single-worker", "--", "/usr/bin/true"])

        execute.assert_called_once()
        argv, command = execute.call_args.args
        self.assertEqual(argv[0], "/usr/bin/systemd-run")
        self.assertEqual(command, ["/usr/bin/true"])
        self.assertIn("--scope", argv)
        self.assertIn("--unit=myworkflow-heavy.scope", argv)

    def test_scope_pipe_releases_both_ends_on_partial_setup_failure(self):
        failure = OSError(errno.EMFILE, "descriptor limit")
        for duplicates, expected in (([failure], [1, 2]), ([8, failure], [1, 2, 8])):
            with self.subTest(expected=expected), ExitStack() as stack:
                stack.enter_context(patch.object(os, "pipe", return_value=(1, 2)))
                stack.enter_context(patch.object(fcntl, "fcntl", side_effect=duplicates))
                close = stack.enter_context(patch.object(os, "close"))
                with self.assertRaises(OSError) as error:
                    run_lim.scope_status_pipe()
                self.assertIs(error.exception, failure)
                self.assertCountEqual([call.args[0] for call in close.call_args_list], expected)

    def test_scope_detects_loss_of_its_supervisor(self):
        reader, writer = os.pipe()
        with run_lim.closing_fd(writer):
            with run_lim.closing_fd(reader):
                run_lim.check_supervisor(writer)
            with self.assertRaises(run_lim.Cancelled) as result:
                run_lim.check_supervisor(writer)
        self.assertEqual(result.exception.sig, signal.SIGTERM)

    def test_launcher_reuses_the_pre_rename_host_lock_and_cooldown(self):
        legacy_path = Path("/var/tmp/myworkflow-heavy")
        real_open = os.open
        with ExitStack() as stack:
            slot = Path(stack.enter_context(tempfile.TemporaryDirectory())) / legacy_path.name
            slot.mkdir(mode=0o700)
            (slot / "idle").touch(mode=0o600)
            legacy_fd = real_open(slot, os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, legacy_fd)
            fcntl.flock(legacy_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

            def open_slot(path, flags):
                self.assertEqual(Path(path), legacy_path)
                return real_open(slot, flags)

            stack.enter_context(patch.object(os, "mkdir"))
            stack.enter_context(patch.object(os, "open", side_effect=open_slot))

            with self.assertRaisesRegex(run_lim.Deferred, "owns the host slot"):
                with run_lim.host_slot():
                    self.fail("launcher acquired the slot while the pre-rename lock was held")
            fcntl.flock(legacy_fd, fcntl.LOCK_UN)
            with run_lim.host_slot() as state_fd:
                self.assertFalse(run_lim.arm_cooldown(state_fd))
            with run_lim.host_slot() as state_fd:
                self.assertTrue(run_lim.arm_cooldown(state_fd))


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.temp = self.stack.enter_context(tempfile.TemporaryDirectory())
        self.path = Path(self.temp) / "fixed-slot"
        self.stack.enter_context(patch.object(run_lim, "STATE", self.path))

    def fake_scope(self):
        scope = Path(self.temp) / "scope"
        scope.mkdir()
        (scope / "cgroup.kill").touch()
        return scope

    def assert_fd_closed(self, fd):
        self.assertIsNotNone(fd)
        with self.assertRaises(OSError) as error:
            os.fstat(fd)
        self.assertEqual(error.exception.errno, errno.EBADF)

    def test_host_lock_and_interrupted_cooldown(self):
        with run_lim.host_slot() as state_fd:
            self.assertTrue(run_lim.arm_cooldown(state_fd))
            run_lim.mark_idle(state_fd)
            with self.assertRaisesRegex(run_lim.Deferred, "owns the host slot"):
                with run_lim.host_slot():
                    self.fail("second launcher acquired the slot")
        with run_lim.host_slot() as state_fd:
            self.assertFalse(run_lim.arm_cooldown(state_fd))
        with run_lim.host_slot() as state_fd:
            self.assertTrue(run_lim.arm_cooldown(state_fd))

    def test_state_replacement_is_rejected(self):
        with run_lim.host_slot() as state_fd:
            self.path.rename(Path(self.temp) / "old-slot")
            self.path.mkdir(mode=0o700)
            with self.assertRaisesRegex(run_lim.Deferred, "host slot changed"):
                run_lim.verify_slot(state_fd)

    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "thermal_sample", return_value=({"package0": 79000}, {"cpu0": 1}))
    @patch.object(run_lim.time, "sleep")
    def test_cooldown_requires_six_stable_samples(self, sleep, thermal, _resources):
        run_lim.qualify_start(cooldown=True)
        self.assertEqual(thermal.call_count, 6)
        self.assertEqual([call.args for call in sleep.call_args_list], [(2,)] * 5)
        thermal.side_effect = [({"package0": 79000}, {"cpu0": 1}), ({"package0": 79000}, {"cpu0": 2})]
        with self.assertRaisesRegex(run_lim.Deferred, "throttle counters changed"):
            run_lim.qualify_start(cooldown=True)

    @patch.object(run_lim.time, "sleep")
    @patch.object(run_lim, "check_thermal")
    @patch.object(run_lim, "memory_budget", return_value=(4 * run_lim.GIB, 2 * run_lim.GIB, run_lim.GIB))
    @patch.object(run_lim, "quota_percent", return_value=200)
    @patch.object(run_lim.signal, "signal")
    def test_admission_ignores_swap_in_and_defers_on_swap_out(self, _signal, _quota, _budget, _thermal, _sleep):
        scope = self.fake_scope()
        (scope / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        vmstat = iter(("pswpin 10\npswpout 11", *("pswpin 15\npswpout 11",) * 5,
                       "pswpin 15\npswpout 12"))
        worker = MagicMock()
        worker.poll.return_value = None
        worker.wait.return_value = 0
        real_read = run_lim.read

        def read(path):
            if path.name == "vmstat":
                return next(vmstat)
            return "some avg10=0.00" if path.is_relative_to("/proc/pressure") else real_read(path)

        with patch.object(run_lim, "read", side_effect=read), patch.object(
            run_lim, "verify_scope", return_value=scope
        ), patch.object(run_lim.subprocess, "Popen", return_value=worker) as launch:
            self.assertEqual(run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"]), 0)
            with self.assertRaisesRegex(run_lim.Deferred, "host is actively swapping"):
                run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])
            launch.assert_called_once()

    @patch.object(run_lim, "quota_percent", return_value=200)
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "thermal_sample", return_value=({"package0": 79000}, {"cpu0": 1}))
    def test_monitor_samples_before_wait_and_propagates_exit_code(self, thermal, resources, quota):
        worker = MagicMock(returncode=None)
        worker.poll.side_effect = lambda: worker.returncode
        baseline = (frozenset({"package0"}), {"cpu0": 1})
        with run_lim.host_slot() as fd, patch.object(run_lim, "verify_slot", wraps=run_lim.verify_slot) as slot:
            checks = (thermal, resources, quota, slot)

            def wait_for_worker(*, timeout):
                self.assertEqual(timeout, 2)
                self.assertEqual([check.call_count for check in checks], [worker.wait.call_count] * 4)
                if worker.wait.call_count == 1:
                    raise subprocess.TimeoutExpired("bwrap", timeout)
                worker.returncode = 7
                return 7

            worker.wait.side_effect = wait_for_worker
            self.assertEqual(run_lim.monitor(worker, baseline, 1, 200, fd), (7, (1, 0)))
            self.assertEqual([check.call_count for check in checks], [2] * 4)

    def test_monitor_preserves_exit_if_worker_finishes_during_failed_sample(self):
        worker = MagicMock(returncode=7)
        worker.poll.side_effect = [None, 7]
        with patch.object(run_lim, "sample_host", side_effect=run_lim.ThermalDeferred("hot")), patch.object(
            run_lim, "diagnostic"
        ) as diagnostic:
            self.assertEqual(run_lim.monitor(worker, None, 1, 200, None), (7, None))
        diagnostic.assert_called_once_with("leaving cooldown armed after workload exit: hot")

    @patch.object(run_lim, "sample_host", side_effect=[(run_lim.GIB, 2), (run_lim.GIB, 3), (run_lim.GIB, 4)])
    def test_monitor_defers_after_three_swap_out_samples(self, _sample):
        worker = MagicMock()
        worker.poll.return_value = None
        worker.wait.side_effect = subprocess.TimeoutExpired("bwrap", run_lim.INTERVAL)
        with self.assertRaisesRegex(run_lim.Deferred, "host swapping continued"):
            run_lim.monitor(worker, None, 1, 200, None)
        self.assertEqual(worker.wait.call_count, 2)

    def test_scoped_workload_returns_zero_and_cleans_up_with_reduced_memory_cap(self):
        scope = self.fake_scope()
        cap = 2 * run_lim.GIB
        verify_scope = self.stack.enter_context(patch.object(run_lim, "verify_scope", return_value=scope))
        configure_scope = self.stack.enter_context(patch.object(run_lim.subprocess, "run"))

        self.assert_scoped_workload_exit(scope, cap, worker_code=0, expected_code=0)

        configure_scope.assert_called_once_with(
            ["/usr/bin/systemctl", "--user", "--runtime", "set-property", run_lim.UNIT,
             f"MemoryMax={run_lim.GIB}"], check=True, timeout=run_lim.INTERVAL,
        )
        self.assertEqual([call.args for call in verify_scope.call_args_list], [(200, cap), (200, run_lim.GIB)])

    def test_scoped_workload_returns_143_and_cleans_up_after_signal_exit(self):
        scope = self.fake_scope()
        self.stack.enter_context(patch.object(run_lim, "verify_scope", return_value=scope))
        self.assert_scoped_workload_exit(scope, run_lim.GIB, worker_code=-signal.SIGTERM, expected_code=143)

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "qualify_start", return_value=(None, 1))
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    def test_hot_post_exit_sample_preserves_success_and_leaves_cooldown_armed(self, _resources, _qualify, _signal):
        scope = self.fake_scope()
        (scope / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        worker = MagicMock()
        worker.poll.return_value = None
        worker.wait.return_value = 0
        samples = [(run_lim.GIB, 1), (run_lim.GIB, 1), run_lim.ThermalDeferred("hot")]
        with patch.object(run_lim, "verify_scope", return_value=scope), patch.object(
            run_lim.subprocess, "Popen", return_value=worker
        ), patch.object(run_lim, "sample_host", side_effect=samples), patch.object(run_lim, "diagnostic"):
            self.assertEqual(run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"]), 0)
        self.assertFalse((self.path / "idle").exists())
        worker.kill.assert_not_called()

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "quota_percent", return_value=200)
    @patch.object(run_lim.time, "sleep")
    @patch.object(run_lim, "thermal_sample", return_value=({"package0": 79000}, {"cpu0": 1}))
    def test_post_exit_sample_counts_toward_swap_stop_threshold(self, _thermal, _sleep, _quota, _signal):
        scope = self.fake_scope()
        (scope / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        worker = MagicMock()
        worker.poll.return_value = None
        worker.wait.side_effect = [subprocess.TimeoutExpired("bwrap", 2), 7]
        resources = [(run_lim.GIB, swapout) for swapout in (1, 1, 1, 2, 3, 4)]
        with patch.object(run_lim, "verify_scope", return_value=scope), patch.object(
            run_lim.subprocess, "Popen", return_value=worker
        ), patch.object(run_lim, "host_resources", side_effect=resources), patch.object(run_lim, "diagnostic") as report:
            self.assertEqual(run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/false"]), 7)
        self.assertFalse((self.path / "idle").exists())
        self.assertIn("host swapping continued for three samples", report.call_args.args[0])
        worker.kill.assert_not_called()

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "qualify_start", return_value=(None, 1))
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "sample_host", return_value=(run_lim.GIB, 1))
    def test_idle_sync_failure_preserves_completed_command_status(self, _sample, _resources, _qualify, _signal):
        scope = self.fake_scope()
        (scope / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        worker = MagicMock()
        worker.poll.return_value = None
        worker.wait.return_value = 7
        idle = self.path / "idle"
        real_fsync = os.fsync

        def fsync(fd):
            if idle.exists():
                raise OSError(errno.EIO, "idle sync failed")
            real_fsync(fd)

        with patch.object(run_lim, "verify_scope", return_value=scope), patch.object(
            run_lim.subprocess, "Popen", return_value=worker
        ), patch.object(run_lim.os, "fsync", side_effect=fsync), patch.object(run_lim, "diagnostic") as report:
            self.assertEqual(run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/false"]), 7)
        self.assertFalse(idle.exists())
        self.assertIn("idle sync failed", report.call_args.args[0])
        worker.kill.assert_not_called()

    @patch.object(run_lim, "quota_percent", return_value=200)
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "thermal_sample", return_value=({"package0": 79000}, {"cpu0": 1}))
    def assert_scoped_workload_exit(self, scope, cap, thermal, resources, quota, *, worker_code, expected_code):
        (scope / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        worker = MagicMock(returncode=None)
        worker.poll.side_effect = lambda: worker.returncode
        baseline = (frozenset({"package0"}), {"cpu0": 1})
        real_open = os.open
        kill_fd = None

        def open_file(path, *args, **kwargs):
            nonlocal kill_fd
            fd = real_open(path, *args, **kwargs)
            if path == scope / "cgroup.kill":
                kill_fd = fd
            return fd

        def launch_worker(*_args, **_kwargs):
            for check in (thermal, quota, slot):
                check.assert_called_once()
            self.assertEqual(resources.call_count, 2)
            return worker

        def wait_for_worker(*, timeout):
            worker.returncode = worker_code
            return worker.returncode

        worker.wait.side_effect = wait_for_worker
        self.stack.enter_context(patch.object(run_lim.os, "open", side_effect=open_file))
        self.stack.enter_context(patch.object(run_lim.signal, "signal"))
        self.stack.enter_context(patch.object(run_lim, "qualify_start", return_value=(baseline, 1)))
        self.stack.enter_context(patch.object(run_lim.subprocess, "Popen", side_effect=launch_worker))
        slot = self.stack.enter_context(patch.object(run_lim, "verify_slot", wraps=run_lim.verify_slot))
        empty = self.stack.enter_context(patch.object(
            run_lim, "scope_empty_except_monitor", wraps=run_lim.scope_empty_except_monitor
        ))
        idle = self.stack.enter_context(patch.object(run_lim, "mark_idle", wraps=run_lim.mark_idle))

        self.assertEqual(run_lim.run_workload_in_scope(200, cap, ["/usr/bin/true"]), expected_code)
        empty.assert_called_once_with(scope)
        idle.assert_called_once()
        self.assertTrue((self.path / "idle").is_file())
        self.assert_fd_closed(kill_fd)

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "sample_host", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "qualify_start", return_value=(None, 1))
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    def test_cancelled_workload_stops_and_closes_kill_descriptor(self, _resources, _qualify, _sample, _signal):
        scope = self.fake_scope()
        (scope / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        cancellation = run_lim.Cancelled(signal.SIGTERM)
        worker = MagicMock(returncode=None)
        worker.poll.return_value = None
        worker.wait.side_effect = [cancellation, 0]
        self.stack.enter_context(patch.object(run_lim, "verify_scope", return_value=scope))
        self.stack.enter_context(patch.object(run_lim.subprocess, "Popen", return_value=worker))
        stop = self.stack.enter_context(patch.object(run_lim, "stop", wraps=run_lim.stop))

        with self.assertRaises(run_lim.Cancelled) as error:
            run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])

        self.assertIs(error.exception, cancellation)
        stop.assert_called_once_with(scope, ANY, worker, f"signal {signal.SIGTERM}")
        worker.kill.assert_called_once_with()
        self.assert_fd_closed(stop.call_args.args[1])
        self.assertFalse((self.path / "idle").exists())

    @patch.object(run_lim, "sample_host", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "qualify_start", return_value=(None, 1))
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    def test_second_cancellation_during_stop_kills_scope_and_preserves_first(self, _resources, _qualify, _sample):
        scope = self.fake_scope()
        (scope / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        cancellation = run_lim.Cancelled(signal.SIGTERM)
        signals = (signal.SIGHUP, signal.SIGINT, signal.SIGTERM)
        for sig in signals:
            self.addCleanup(signal.signal, sig, signal.getsignal(sig))
        handlers_during_wait = []

        def wait_for_worker(*, timeout):
            if timeout == run_lim.INTERVAL:
                raise cancellation
            handlers_during_wait.extend(signal.getsignal(sig) for sig in signals)
            for sig in signals:
                signal.raise_signal(sig)
            raise run_lim.Cancelled(signal.SIGHUP)

        worker = MagicMock(returncode=None)
        worker.poll.return_value = None
        worker.wait.side_effect = wait_for_worker
        self.stack.enter_context(patch.object(run_lim, "verify_scope", return_value=scope))
        self.stack.enter_context(patch.object(run_lim.subprocess, "Popen", return_value=worker))
        stop = self.stack.enter_context(patch.object(run_lim, "stop", wraps=run_lim.stop))

        with self.assertRaises(run_lim.Cancelled) as error:
            run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])

        self.assertEqual((scope / "cgroup.kill").read_bytes(), b"1")
        self.assertIs(error.exception, cancellation)
        self.assertEqual(handlers_during_wait, [signal.SIG_IGN] * 3)
        self.assertEqual([signal.getsignal(sig) for sig in signals], [run_lim.cancel] * 3)
        self.assert_fd_closed(stop.call_args.args[1])
        self.assertFalse((self.path / "idle").exists())

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "sample_host", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "qualify_start", return_value=(None, 1))
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    def test_cgroup_kill_write_failure_reports_error_and_preserves_cancellation(
        self, _resources, _qualify, _sample, _signal
    ):
        scope = self.fake_scope()
        (scope / "cgroup.procs").write_text(f"{os.getpid()}\n{os.getpid() + 1}\n", encoding="ascii")
        self.stack.enter_context(patch.object(run_lim, "verify_scope", return_value=scope))
        self.stack.enter_context(patch.object(run_lim.select, "select", return_value=([], [2], [])))
        for write_error in (OSError(errno.EIO, "Input/output error"), None):
            with self.subTest(write_error=write_error):
                cancellation = run_lim.Cancelled(signal.SIGTERM)
                diagnostic = bytearray()
                kill_fd = None
                real_close = os.close

                def write(fd, data):
                    nonlocal kill_fd
                    if fd == 2:
                        diagnostic.extend(data)
                        return len(data)
                    kill_fd = fd
                    self.assertEqual(data, b"1")
                    if write_error is not None:
                        raise write_error
                    return 0

                def close(fd):
                    real_close(fd)
                    if fd == kill_fd:
                        raise OSError(errno.EIO, "cgroup.kill close failed")

                with ExitStack() as stack:
                    stack.enter_context(patch.object(run_lim.subprocess, "Popen", side_effect=cancellation))
                    stack.enter_context(patch.object(run_lim.os, "write", side_effect=write))
                    stack.enter_context(patch.object(run_lim.os, "close", side_effect=close))
                    with self.assertRaises(run_lim.Cancelled) as error:
                        run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])

                self.assertIs(error.exception, cancellation)
                self.assertIn(b"run-lim: workload cleanup failed:", diagnostic)
                self.assertIn(b"cgroup.kill close failed", diagnostic)
                if write_error is not None:
                    self.assertIn(b"Input/output error", diagnostic)
                else:
                    self.assertIn(b"could not kill the workload cgroup", diagnostic)
                self.assert_fd_closed(kill_fd)
                self.assertFalse((self.path / "idle").exists())

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "sample_host", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "qualify_start", return_value=(None, 1))
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    def test_cancelled_worker_launch_kills_scope_residue(self, _resources, _qualify, _sample, _signal):
        scope = self.fake_scope()
        cancellation = run_lim.Cancelled(signal.SIGTERM)
        self.stack.enter_context(patch.object(run_lim, "verify_scope", return_value=scope))
        stop = self.stack.enter_context(patch.object(run_lim, "stop", wraps=run_lim.stop))

        def launch_worker(*_args, **_kwargs):
            pid = os.getpid()
            (scope / "cgroup.procs").write_text(f"{pid}\n{pid + 1}\n", encoding="ascii")
            raise cancellation

        self.stack.enter_context(patch.object(run_lim.subprocess, "Popen", side_effect=launch_worker))
        with run_lim.host_slot() as fd:
            run_lim.mark_idle(fd)

        with self.assertRaises(run_lim.Cancelled) as error:
            run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])

        self.assertIs(error.exception, cancellation)
        stop.assert_called_once_with(scope, ANY, None, f"signal {signal.SIGTERM}")
        self.assertEqual((scope / "cgroup.kill").read_bytes(), b"1")
        self.assert_fd_closed(stop.call_args.args[1])
        self.assertFalse((self.path / "idle").exists())

    @patch.object(run_lim, "quota_percent", return_value=200)
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "thermal_sample")
    def test_monitor_stops_if_a_package_sensor_disappears(self, thermal, _resources, _quota):
        stable = ({"package0": 79000, "package1": 79000}, {"cpu0": 1})
        thermal.side_effect = [stable, stable, ({"package0": 79000}, {"cpu0": 1})]
        worker = MagicMock(returncode=None)
        worker.poll.return_value = None
        worker.wait.side_effect = [subprocess.TimeoutExpired("bwrap", 2), 0]
        baseline = (frozenset({"package0", "package1"}), {"cpu0": 1})
        self.stack.enter_context(patch.object(run_lim, "verify_scope", return_value=self.fake_scope()))
        self.stack.enter_context(patch.object(run_lim.signal, "signal"))
        self.stack.enter_context(patch.object(run_lim, "qualify_start", return_value=(baseline, 1)))
        self.stack.enter_context(patch.object(run_lim.subprocess, "Popen", return_value=worker))
        self.stack.enter_context(patch.object(run_lim, "scope_empty_except_monitor", return_value=True))
        with self.assertRaisesRegex(run_lim.Deferred, "package sensor set changed"):
            run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])
        worker.kill.assert_called_once_with()
        self.assertFalse((self.path / "idle").exists())

    @patch.object(run_lim, "qualify_start", side_effect=run_lim.ThermalDeferred("thermal gate"))
    @patch.object(run_lim.subprocess, "Popen")
    def test_admission_failure_never_launches(self, launch, _qualify):
        scope = self.fake_scope()
        with run_lim.host_slot() as fd:
            run_lim.mark_idle(fd)
        with patch.object(run_lim, "verify_scope", return_value=scope), patch.object(run_lim.signal, "signal"):
            with self.assertRaisesRegex(run_lim.Deferred, "thermal gate"):
                run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])
        launch.assert_not_called()
        self.assertFalse((self.path / "idle").exists())

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "qualify_start", side_effect=run_lim.Deferred("host is actively swapping"))
    @patch.object(run_lim.subprocess, "Popen")
    def test_nonthermal_admission_failure_restores_preexisting_idle_marker(self, launch, qualify, _signal):
        scope = self.fake_scope()
        with run_lim.host_slot() as fd:
            run_lim.mark_idle(fd)
        with patch.object(run_lim, "verify_scope", return_value=scope):
            with self.assertRaisesRegex(run_lim.Deferred, "host is actively swapping"):
                run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])
        qualify.assert_called_once_with(False)
        launch.assert_not_called()
        self.assertTrue((self.path / "idle").exists())

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim.time, "sleep")
    @patch.object(run_lim, "thermal_sample", return_value=({"package0": 79000}, {"cpu0": 1}))
    def test_admission_reuses_cooldown_completed_before_resource_refusal(self, thermal, _sleep, _signal):
        scope = self.fake_scope()
        resources = [(run_lim.GIB, 1), run_lim.Deferred("host pressure"),
                     (run_lim.GIB, 1), run_lim.Deferred("host pressure")]
        with patch.object(run_lim, "verify_scope", return_value=scope), patch.object(
            run_lim, "host_resources", side_effect=resources
        ), patch.object(run_lim.subprocess, "Popen") as launch:
            with self.assertRaisesRegex(run_lim.Deferred, "host pressure"):
                run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])
            self.assertEqual(thermal.call_count, 6)
            self.assertTrue((self.path / "idle").is_file())

            with self.assertRaisesRegex(run_lim.Deferred, "host pressure"):
                run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])
            self.assertEqual(thermal.call_count, 8)
            launch.assert_not_called()

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim.time, "sleep")
    @patch.object(run_lim, "thermal_sample", return_value=({"package0": 79000}, {"cpu0": 1}))
    def test_admission_retains_cooldown_if_resource_read_stops_qualification(self, thermal, _sleep, _signal):
        scope = self.fake_scope()
        with patch.object(run_lim, "verify_scope", return_value=scope), patch.object(
            run_lim, "host_resources", side_effect=run_lim.Deferred("host pressure")
        ), patch.object(run_lim.subprocess, "Popen") as launch:
            with self.assertRaisesRegex(run_lim.Deferred, "host pressure"):
                run_lim.run_workload_in_scope(200, run_lim.GIB, ["/usr/bin/true"])
        self.assertEqual(thermal.call_count, 5)
        self.assertFalse((self.path / "idle").exists())
        launch.assert_not_called()

    def test_failed_final_memory_or_swap_check_never_launches(self):
        scope = self.fake_scope()
        cap, reduced_cap = 2 * run_lim.GIB, run_lim.GIB
        swap = 1
        for qualified_cap, final_cap, final_swap in (
            (cap, cap - run_lim.STEP, swap),
            (cap, cap, 2),
            (reduced_cap, reduced_cap - run_lim.STEP, swap),
        ):
            with ExitStack() as stack:
                stack.enter_context(self.subTest(qualified_cap=qualified_cap, final_cap=final_cap, final_swap=final_swap))
                stack.enter_context(patch.object(run_lim.signal, "signal"))
                stack.enter_context(patch.object(run_lim, "verify_scope", return_value=scope))
                stack.enter_context(patch.object(run_lim, "qualify_start", return_value=(None, swap)))
                stack.enter_context(patch.object(run_lim, "host_resources", return_value=(qualified_cap, swap)))
                stack.enter_context(patch.object(run_lim, "sample_host", return_value=(final_cap, final_swap)))
                stack.enter_context(patch.object(run_lim.subprocess, "run"))
                launch = stack.enter_context(patch.object(
                    run_lim.subprocess, "Popen", side_effect=AssertionError("worker launched after failed admission")
                ))

                with self.assertRaisesRegex(run_lim.Deferred, "host memory or swapping changed"):
                    run_lim.run_workload_in_scope(200, cap, ["/usr/bin/true"])
                launch.assert_not_called()
                self.assertTrue((self.path / "idle").is_file())

    def test_failed_process_tree_stop_uses_cgroup_kill(self):
        worker = MagicMock()
        worker.poll.return_value = None
        worker.wait.side_effect = subprocess.TimeoutExpired("bwrap", 1)
        with patch.object(run_lim.os, "write", return_value=1) as write, patch.object(
            run_lim.select, "select", return_value=([], [2], [])
        ):
            run_lim.stop(Path("/scope"), 123, worker, "package sensor set changed")
        worker.kill.assert_called_once_with()
        self.assertEqual([call.args for call in write.call_args_list], [
            (2, b"run-lim: stopping workload: package sensor set changed\n"), (123, b"1"),
        ])

    def test_missing_systemd_run_defers_instead_of_software_error(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(run_lim.os, "geteuid", return_value=max(1, os.geteuid())))
            stack.enter_context(patch.object(run_lim.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)))
            stack.enter_context(patch.object(run_lim.os, "access", side_effect=lambda p, m: p != "/usr/bin/systemd-run"))
            stack.enter_context(patch.object(run_lim, "run_scope", side_effect=AssertionError("scope should not launch")))
            with self.assertRaisesRegex(run_lim.Deferred, "/usr/bin/systemd-run is required"):
                run_lim.main(["--single-worker", "--", "/usr/bin/true"])


class ThermalAndResourceTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.temp = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.hwmon = self.temp / "hwmon"
        self.cpu = self.temp / "cpu"
        self.hwmon.mkdir()
        self.cpu.mkdir()
        self.stack.enter_context(patch.object(run_lim, "HWMON", self.hwmon))
        self.stack.enter_context(patch.object(run_lim, "CPU", self.cpu))

    def _add_hwmon(self, index, driver, sensors):
        node = self.hwmon / f"hwmon{index}"
        node.mkdir()
        (node / "name").write_text(f"{driver}\n", encoding="ascii")
        for idx, (label, value) in enumerate(sensors, 1):
            (node / f"temp{idx}_label").write_text(f"{label}\n", encoding="ascii")
            (node / f"temp{idx}_input").write_text(f"{value}\n", encoding="ascii")
        return node

    def test_thermal_sample_coretemp_packages_and_throttle_counters(self):
        self._add_hwmon(0, "nvme", [("Composite", 41000)])
        core = self._add_hwmon(1, "coretemp", [
            ("Package id 0", 62000), ("Core 0", 60000), ("Package id 1", 65000),
        ])
        throttle = self.cpu / "cpu0" / "thermal_throttle"
        throttle.mkdir(parents=True)
        pkg_count = throttle / "package_throttle_count"
        core_count = throttle / "core_throttle_count"
        pkg_count.write_text("3\n", encoding="ascii")
        core_count.write_text("7\n", encoding="ascii")

        temps, counters = run_lim.thermal_sample()
        self.assertEqual(temps, {core / "temp1_label": 62000, core / "temp3_label": 65000})
        self.assertEqual(counters, {pkg_count: 3, core_count: 7})

    def test_thermal_sample_k10temp_prefers_tdie_and_falls_back_to_tctl(self):
        amd = self._add_hwmon(0, "k10temp", [("Tctl", 70000), ("Tdie", 61000), ("Tccd1", 59000)])
        temps, _ = run_lim.thermal_sample()
        self.assertEqual(temps, {amd / "temp2_label": 61000})

        (amd / "temp2_label").unlink()
        (amd / "temp2_input").unlink()
        temps, _ = run_lim.thermal_sample()
        self.assertEqual(temps, {amd / "temp1_label": 70000})

    def test_thermal_sample_rejects_missing_drivers_sensors_and_out_of_range(self):
        with self.assertRaisesRegex(run_lim.Deferred, "package readings are unavailable"):
            run_lim.thermal_sample()

        self._add_hwmon(0, "coretemp", [("Core 0", 50000)])
        with self.assertRaisesRegex(run_lim.Deferred, "cannot identify a package sensor for coretemp"):
            run_lim.thermal_sample()

        (self.hwmon / "hwmon0" / "temp1_label").write_text("Package id 0\n", encoding="ascii")
        for valid in (-40000, 150000):
            (self.hwmon / "hwmon0" / "temp1_input").write_text(f"{valid}\n", encoding="ascii")
            temps, _ = run_lim.thermal_sample()
            self.assertEqual(list(temps.values()), [valid])

        for invalid in (-40001, 150001):
            (self.hwmon / "hwmon0" / "temp1_input").write_text(f"{invalid}\n", encoding="ascii")
            with self.assertRaisesRegex(run_lim.Deferred, "invalid package temperature"):
                run_lim.thermal_sample()

    def test_check_thermal_enforces_limit_and_wraps_sample_errors(self):
        with patch.object(run_lim, "thermal_sample", return_value=({"p0": 84999}, {})):
            self.assertEqual(run_lim.check_thermal(85000, None), (frozenset({"p0"}), {}))
        for temp in (85000, 91000):
            with patch.object(run_lim, "thermal_sample", return_value=({"p0": temp}, {})):
                with self.assertRaisesRegex(run_lim.ThermalDeferred, "CPU package is"):
                    run_lim.check_thermal(85000, None)
        for error in (run_lim.Deferred("missing"), OSError("io"), ValueError("bad int")):
            with patch.object(run_lim, "thermal_sample", side_effect=error):
                with self.assertRaises(run_lim.ThermalDeferred):
                    run_lim.check_thermal(85000, None)

    def test_memory_budget_rejects_bad_units_and_impossible_readings(self):
        cases = (
            ("MemTotal: 8192 MB\nMemAvailable: 4096 MB\n", "unrecognized host memory units"),
            ("MemTotal: 8192 kB\nMemAvailable: 0 kB\n", "invalid host memory readings"),
            ("MemTotal: 8192 kB\nMemAvailable: 9000 kB\n", "invalid host memory readings"),
        )
        for content, message in cases:
            with self.subTest(message=message), patch.object(run_lim, "read", return_value=content):
                with self.assertRaisesRegex(run_lim.Deferred, message):
                    run_lim.memory_budget()

    def test_host_resources_rejects_reserve_breach_and_pressure_limits(self):
        with patch.object(run_lim, "memory_budget", return_value=(2 * run_lim.GIB, 2 * run_lim.GIB, 0)):
            with self.assertRaisesRegex(run_lim.Deferred, "host memory reached its reserve"):
                run_lim.host_resources()

        for resource, bad_avg in (("cpu", "10.00"), ("cpu", "-0.01"), ("cpu", "nan"),
                                  ("memory", "5.00"), ("memory", "-0.01"), ("memory", "nan")):
            proc = {
                Path("/proc/pressure/cpu"): "some avg10=0.00\n",
                Path("/proc/pressure/memory"): "some avg10=0.00\n",
                Path("/proc/vmstat"): "pswpout 0\n",
            }
            proc[Path("/proc/pressure") / resource] = f"some avg10={bad_avg}\n"
            with self.subTest(resource=resource, bad_avg=bad_avg), \
                    patch.object(run_lim, "memory_budget", return_value=(4 * run_lim.GIB, 2 * run_lim.GIB, run_lim.GIB)), \
                    patch.object(run_lim, "read", side_effect=lambda p: proc[p]):
                with self.assertRaisesRegex(run_lim.Deferred, f"host {resource} pressure is too high"):
                    run_lim.host_resources()

    def test_sample_host_rejects_shrunk_cpu_affinity(self):
        with patch.object(run_lim, "check_thermal"), patch.object(run_lim, "verify_slot"), \
                patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 0)), \
                patch.object(run_lim, "quota_percent", return_value=50):
            with self.assertRaisesRegex(run_lim.Deferred, "available CPU set shrank"):
                run_lim.sample_host(85000, None, 100, 3)


class ScopeAndIsolationTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.temp = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.cgroup_root = self.temp / "cgroup"
        self.scope = self.cgroup_root / "user.slice" / run_lim.UNIT
        self.scope.mkdir(parents=True)
        self.state = self.temp / "state"
        self.stack.enter_context(patch.object(run_lim, "CGROUP", self.cgroup_root))
        self.stack.enter_context(patch.object(run_lim, "STATE", self.state))

    def _write_scope_controls(self, quota=100, cap=run_lim.GIB):
        controls = {
            "cpu.max": f"{quota * 1000} 100000",
            "cpu.weight": "25",
            "memory.max": str(cap),
            "memory.swap.max": "0",
        }
        for name, value in controls.items():
            (self.scope / name).write_text(f"{value}\n", encoding="ascii")

    def test_verify_scope_accepts_valid_v2_scope_and_rejects_mismatches(self):
        self._write_scope_controls(quota=100, cap=run_lim.GIB)
        real_read = run_lim.read
        cgroup_line = f"0::/user.slice/{run_lim.UNIT}"

        def read(path):
            if path == Path("/proc/self/cgroup"):
                return cgroup_line
            return real_read(path)

        with patch.object(run_lim, "read", side_effect=read), \
                patch.object(run_lim.os, "getpriority", return_value=10), \
                patch.object(run_lim, "quota_percent", return_value=100):
            self.assertEqual(run_lim.verify_scope(100, run_lim.GIB), self.scope)

            for setting in ("cpu.max", "cpu.weight", "memory.max", "memory.swap.max"):
                with self.subTest(setting=setting):
                    original = (self.scope / setting).read_text(encoding="ascii")
                    (self.scope / setting).write_text("max\n", encoding="ascii")
                    try:
                        with self.assertRaisesRegex(run_lim.Deferred, f"unexpected effective {setting}"):
                            run_lim.verify_scope(100, run_lim.GIB)
                    finally:
                        (self.scope / setting).write_text(original, encoding="ascii")

            for bad_quota, bad_cap in ((0, run_lim.GIB), (101, run_lim.GIB),
                                       (100, run_lim.STEP - 1), (100, 6 * run_lim.GIB + 1)):
                with self.subTest(quota=bad_quota, cap=bad_cap):
                    with self.assertRaisesRegex(run_lim.Deferred, "invalid scope budget"):
                        run_lim.verify_scope(bad_quota, bad_cap)

        with patch.object(run_lim, "read", return_value="1:name=systemd:/user.slice"):
            with self.assertRaisesRegex(run_lim.Deferred, "unified cgroup v2"):
                run_lim.verify_scope(100, run_lim.GIB)

        with patch.object(run_lim, "read", return_value="0::/user.slice/other.scope"), \
                patch.object(run_lim.os, "getpriority", return_value=10):
            with self.assertRaisesRegex(run_lim.Deferred, "fixed systemd scope"):
                run_lim.verify_scope(100, run_lim.GIB)

        with patch.object(run_lim, "read", return_value=cgroup_line), \
                patch.object(run_lim.os, "getpriority", return_value=0):
            with self.assertRaisesRegex(run_lim.Deferred, "low priority"):
                run_lim.verify_scope(100, run_lim.GIB)

    def test_worker_command_builds_bwrap_isolation(self):
        argv = run_lim.worker_command(["/usr/bin/python3", "-V"])
        self.assertEqual(argv[0], "/usr/bin/bwrap")
        for flag in ("--unshare-user", "--unshare-pid", "--disable-userns", "--die-with-parent"):
            self.assertIn(flag, argv)
        pairs = list(zip(argv, argv[1:]))
        for pair in (("--cap-drop", "ALL"), ("--tmpfs", str(self.state)), ("--tmpfs", "/run/user"),
                     ("--unsetenv", "XDG_RUNTIME_DIR"), ("--unsetenv", "DBUS_SESSION_BUS_ADDRESS"),
                     ("--chdir", os.getcwd())):
            self.assertIn(pair, pairs)
        self.assertEqual(argv[-3:], ["--", "/usr/bin/python3", "-V"])

    def test_scope_empty_except_monitor_rejects_child_subdirectories(self):
        (self.scope / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        self.assertTrue(run_lim.scope_empty_except_monitor(self.scope))
        (self.scope / "nested").mkdir()
        self.assertFalse(run_lim.scope_empty_except_monitor(self.scope))

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "sample_host", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "qualify_start", return_value=(None, 1))
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    def test_workload_sanitizes_env_and_writes_status_start_marker(self, _resources, _qualify, _sample, _signal):
        (self.scope / "cgroup.kill").touch()
        (self.scope / "cgroup.procs").write_text(f"{os.getpid()}\n", encoding="ascii")
        worker = MagicMock(returncode=0)
        worker.poll.return_value = 0
        read_fd, write_fd = os.pipe()
        os.set_inheritable(write_fd, True)
        with run_lim.closing_fd(read_fd), run_lim.closing_fd(write_fd), \
                patch.dict(os.environ, {"OMP_NUM_THREADS": "16", "CUDA_VISIBLE_DEVICES": "0"}, clear=False), \
                patch.object(run_lim, "verify_scope", return_value=self.scope), \
                patch.object(run_lim.subprocess, "Popen", return_value=worker) as popen:
            self.assertEqual(run_lim.run_workload_in_scope(100, run_lim.GIB, ["/usr/bin/true"], write_fd), 0)
            self.assertFalse(os.get_inheritable(write_fd))
            self.assertEqual(os.read(read_fd, 4), b"\0")
        env = popen.call_args.kwargs["env"]
        for name in run_lim.THREAD_POOLS:
            self.assertEqual(env[name], "1")
        for name in run_lim.GPU_SELECTORS:
            self.assertEqual(env[name], "")

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "qualify_start", return_value=(None, 1))
    @patch.object(run_lim, "host_resources", return_value=(run_lim.STEP - 1, 1))
    def test_admission_defers_when_available_cap_drops_below_step(self, _resources, _qualify, _signal):
        (self.scope / "cgroup.kill").touch()
        with patch.object(run_lim, "verify_scope", return_value=self.scope), \
                patch.object(run_lim.subprocess, "Popen") as popen:
            with self.assertRaisesRegex(run_lim.Deferred, "insufficient available memory"):
                run_lim.run_workload_in_scope(100, run_lim.GIB, ["/usr/bin/true"])
        popen.assert_not_called()
        self.assertTrue((self.state / "idle").is_file())

    @patch.object(run_lim.signal, "signal")
    @patch.object(run_lim, "sample_host", return_value=(run_lim.GIB, 1))
    @patch.object(run_lim, "qualify_start", return_value=(None, 1))
    @patch.object(run_lim, "host_resources", return_value=(run_lim.GIB, 1))
    def test_residue_after_exit_reports_stop_status_and_handles_broken_status_pipe(
        self, _resources, _qualify, _sample, _signal
    ):
        (self.scope / "cgroup.kill").touch()
        (self.scope / "cgroup.procs").write_text(f"{os.getpid()}\n{os.getpid() + 999}\n", encoding="ascii")
        worker = MagicMock(returncode=0)
        worker.poll.return_value = 0

        read_fd, write_fd = os.pipe()
        with run_lim.closing_fd(read_fd), run_lim.closing_fd(write_fd), \
                patch.object(run_lim, "verify_scope", return_value=self.scope), \
                patch.object(run_lim.subprocess, "Popen", return_value=worker):
            with self.assertRaisesRegex(run_lim.Deferred, "processes remained in the scope"):
                run_lim.run_workload_in_scope(100, run_lim.GIB, ["/usr/bin/true"], write_fd)
            self.assertEqual(os.read(read_fd, 4), bytes([0, os.EX_TEMPFAIL]))
        self.assertEqual((self.scope / "cgroup.kill").read_bytes(), b"1")

        # Broken status pipe on error reporting must log diagnostics and still run cleanup.
        (self.scope / "cgroup.kill").write_bytes(b"")
        real_write = os.write
        read_fd2, write_fd2 = os.pipe()
        with run_lim.closing_fd(read_fd2), run_lim.closing_fd(write_fd2), \
                patch.object(run_lim, "verify_scope", return_value=self.scope), \
                patch.object(run_lim.subprocess, "Popen", return_value=worker), \
                patch.object(run_lim, "diagnostic") as report:
            def flaky_write(fd, data):
                if fd == write_fd2 and data != b"\0":
                    raise OSError(errno.EPIPE, "broken pipe")
                return real_write(fd, data)
            with patch.object(run_lim.os, "write", side_effect=flaky_write):
                with self.assertRaisesRegex(run_lim.Deferred, "processes remained in the scope"):
                    run_lim.run_workload_in_scope(100, run_lim.GIB, ["/usr/bin/true"], write_fd2)
        self.assertEqual((self.scope / "cgroup.kill").read_bytes(), b"1")
        self.assertTrue(any("could not report workload stop" in c.args[0] for c in report.call_args_list))


class CliAndEdgeCaseTests(unittest.TestCase):
    def test_cancel_and_exit_status_mapping(self):
        with self.assertRaises(run_lim.Cancelled) as err:
            run_lim.cancel(signal.SIGINT, None)
        self.assertEqual(err.exception.sig, signal.SIGINT)
        self.assertEqual(run_lim.exit_status(err.exception), 128 + signal.SIGINT)
        self.assertEqual(run_lim.exit_status(run_lim.Deferred("later")), os.EX_TEMPFAIL)
        self.assertEqual(run_lim.exit_status(run_lim.ThermalDeferred("hot")), os.EX_TEMPFAIL)
        self.assertEqual(run_lim.exit_status(RuntimeError("boom")), os.EX_SOFTWARE)

    def test_diagnostic_swallows_select_oserror(self):
        with patch.object(run_lim.select, "select", side_effect=OSError(errno.EBADF, "bad fd")):
            run_lim.diagnostic("ignored")

    def test_host_slot_rejects_wrong_permissions_and_wrong_owner(self):
        with tempfile.TemporaryDirectory() as temp:
            slot = Path(temp) / "slot"
            slot.mkdir(mode=0o755)
            slot.chmod(0o755)
            with patch.object(run_lim, "STATE", slot):
                with self.assertRaisesRegex(run_lim.Deferred, "unsafe permissions"):
                    with run_lim.host_slot():
                        self.fail("entered host_slot with 0o755")
            slot.chmod(0o700)
            fake_stat = MagicMock(st_uid=os.geteuid() + 1, st_mode=0o040700)
            with patch.object(run_lim, "STATE", slot), patch.object(run_lim.os, "fstat", return_value=fake_stat):
                with self.assertRaisesRegex(run_lim.Deferred, "another account"):
                    with run_lim.host_slot():
                        self.fail("entered host_slot owned by another uid")

    def test_mark_idle_reports_rollback_failure_and_reraises_original(self):
        with tempfile.TemporaryDirectory() as temp:
            slot = Path(temp) / "slot"
            slot.mkdir(mode=0o700)
            fd = os.open(slot, os.O_RDONLY | os.O_DIRECTORY)
            try:
                with patch.object(run_lim.os, "fsync", side_effect=OSError(errno.EIO, "disk err")), \
                        patch.object(run_lim.os, "unlink", side_effect=OSError(errno.EACCES, "denied")), \
                        patch.object(run_lim, "diagnostic") as report:
                    with self.assertRaises(OSError) as err:
                        run_lim.mark_idle(fd)
                self.assertEqual(err.exception.errno, errno.EIO)
                self.assertIn("could not roll back the idle marker", report.call_args.args[0])
            finally:
                os.close(fd)

    def test_monitor_returns_immediately_if_worker_already_exited(self):
        worker = MagicMock(returncode=3)
        worker.poll.return_value = 3
        with patch.object(run_lim, "sample_workload_host", side_effect=AssertionError("should not sample")):
            self.assertEqual(run_lim.monitor(worker, None, 9, 100, None), (3, (9, 0)))

    def test_main_guards_and_internal_scope_dispatch(self):
        with patch.object(run_lim, "run_workload_in_scope", return_value=42) as run_inner:
            self.assertEqual(run_lim.main(["--_scope", "100", "67108864", "7", "/usr/bin/true", "a"]), 42)
        run_inner.assert_called_once_with(100, 67108864, ["/usr/bin/true", "a"], 7)

        for bad_argv in ([], ["--", "/usr/bin/true"], ["--single-worker"], ["--single-worker", "--"],
                         ["--single-worker", "/usr/bin/true"]):
            with self.subTest(bad_argv=bad_argv), patch.object(sys, "stderr"):
                with self.assertRaises(SystemExit) as exited:
                    run_lim.main(bad_argv)
                self.assertEqual(exited.exception.code, 2)

        with patch.object(run_lim.os, "geteuid", return_value=0):
            with self.assertRaisesRegex(run_lim.Deferred, "ordinary Linux workstation account"):
                run_lim.main(["--single-worker", "--", "/usr/bin/true"])

        for virt_code in (0, 2):
            with self.subTest(virt_code=virt_code), \
                    patch.object(run_lim.os, "geteuid", return_value=1000), \
                    patch.object(run_lim.subprocess, "run", return_value=subprocess.CompletedProcess([], virt_code)):
                with self.assertRaisesRegex(run_lim.Deferred, "directly on the workstation"):
                    run_lim.main(["--single-worker", "--", "/usr/bin/true"])

        with patch.object(run_lim.os, "geteuid", return_value=1000), \
                patch.object(run_lim.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)), \
                patch.object(run_lim.os, "access", return_value=True), \
                patch.object(run_lim, "host_resources", return_value=(run_lim.STEP - 1, 0)):
            with self.assertRaisesRegex(run_lim.Deferred, "insufficient available memory"):
                run_lim.main(["--single-worker", "--", "/usr/bin/true"])

    def test_cli_entrypoint_exits_with_expected_codes(self):
        result = subprocess.run([sys.executable, "-B", str(launcher)], capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--single-worker", result.stderr)

        driver = """
import os, runpy, sys
from unittest.mock import patch
launcher, mode = sys.argv[1], sys.argv[2]
if mode == "deferred":
    with patch.object(os, "geteuid", return_value=0):
        sys.argv = [launcher, "--single-worker", "--", "/usr/bin/true"]
        runpy.run_path(launcher, run_name="__main__")
elif mode == "software":
    with patch.object(os, "geteuid", side_effect=RuntimeError("boom")):
        sys.argv = [launcher, "--single-worker", "--", "/usr/bin/true"]
        runpy.run_path(launcher, run_name="__main__")
"""
        for mode, expected_code, expected_text in (
            ("deferred", os.EX_TEMPFAIL, "run-lim: deferred: the launcher requires an ordinary Linux workstation account"),
            ("software", os.EX_SOFTWARE, "run-lim: boom"),
        ):
            with self.subTest(mode=mode):
                proc = subprocess.run([sys.executable, "-B", "-c", driver, str(launcher), mode],
                                      capture_output=True, text=True, timeout=5)
                self.assertEqual(proc.returncode, expected_code)
                self.assertIn(expected_text, proc.stderr)


if __name__ == "__main__":
    unittest.main()
