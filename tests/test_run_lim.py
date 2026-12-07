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

    def test_scope_rejection_is_deferred_and_worker_failure_is_preserved(self):
        child = [sys.executable, "-B", "-c"]
        with self.assertRaisesRegex(run_lim.Deferred, "systemd did not start"):
            run_lim.run_scope([*child, "raise SystemExit(1)"], [])
        with self.assertRaisesRegex(run_lim.Deferred, "systemd did not start"):
            run_lim.run_scope([*child, "import os, sys; os.write(int(sys.argv[1]), b'error'); sys.exit(1)"], [])
        for code in (0, 1, os.EX_TEMPFAIL):
            with self.subTest(code=code):
                script = "import os, sys; os.write(int(sys.argv[1]), bytes([0])); sys.exit(int(sys.argv[2]))"
                self.assertEqual(run_lim.run_scope([*child, script], [str(code)]), code)

    def test_scope_status_pipe_is_separate_from_closed_standard_streams(self):
        wrapper = """
import os
import runpy
import sys

launcher = runpy.run_path(sys.argv[1])
os.close(1)
os.close(2)
try:
    code = launcher["run_scope"]([sys.executable, "-B", "-c", sys.argv[2]], [])
except launcher["Deferred"]:
    sys.exit(os.EX_TEMPFAIL)
sys.exit(code)
"""
        rejected = """
import os
import sys

try:
    os.write(2, b"systemd did not start the scope")
except OSError:
    pass
sys.exit(1)
"""
        started = """
import os
import sys

status_fd = int(sys.argv[1])
assert status_fd > 2
os.write(status_fd, b"\\0")
sys.exit(7)
"""
        for child, expected in ((rejected, os.EX_TEMPFAIL), (started, 7)):
            with self.subTest(expected=expected):
                process = subprocess.run([sys.executable, "-B", "-c", wrapper, str(launcher), child], timeout=5)
                self.assertEqual(process.returncode, expected)

    def test_scope_kill_reports_the_scoped_monitors_stop_reason(self):
        script = ("import os, signal, sys; os.write(int(sys.argv[1]), bytes([0, os.EX_TEMPFAIL])); "
                  "os.kill(os.getpid(), signal.SIGKILL)")
        self.assertEqual(run_lim.run_scope([sys.executable, "-B", "-c", script], []), os.EX_TEMPFAIL)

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


if __name__ == "__main__":
    unittest.main()
