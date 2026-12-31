"""Exercise the launcher/monitor wire protocol without systemd or a real workload."""

import os
from pathlib import Path
import runpy
import signal
import subprocess
import sys
import unittest


LAUNCHER = Path(__file__).resolve().parents[1] / "scripts" / "run-lim"
scope = runpy.run_path(str(LAUNCHER))


def monitor(payload, code=1):
    child = """
import os, signal, sys
fd, payload, code = sys.argv[1:]
os.write(int(fd), bytes.fromhex(payload))
if int(code) < 0:
    os.kill(os.getpid(), -int(code))
sys.exit(int(code))
"""
    return scope["run_scope"]([sys.executable, "-B", "-c", child], [payload.hex(), str(code)])


class ScopeProtocolTests(unittest.TestCase):
    def test_only_the_start_marker_preserves_worker_exit(self):
        for payload in (b"", b"error", b"x\0"):
            with self.subTest(payload=payload), self.assertRaisesRegex(scope["Deferred"], "systemd did not start"):
                monitor(payload)
        for code in (0, 1, os.EX_TEMPFAIL):
            with self.subTest(code=code):
                self.assertEqual(monitor(b"\0", code), code)

    def test_sigkill_requires_a_complete_stop_report(self):
        for code in (os.EX_TEMPFAIL, os.EX_SOFTWARE, 128 + signal.SIGHUP, 128 + signal.SIGINT, 128 + signal.SIGTERM):
            with self.subTest(code=code):
                self.assertEqual(monitor(bytes([0, code]), -signal.SIGKILL), code)
        for payload in (b"\0", b"xx", b"\0File not found", bytes([0, os.EX_TEMPFAIL, 0])):
            with self.subTest(payload=payload):
                self.assertEqual(monitor(payload, -signal.SIGKILL), 128 + signal.SIGKILL)
        self.assertEqual(monitor(b"\0", -signal.SIGTERM), 128 + signal.SIGTERM)

    def test_sigkill_cannot_be_reported_as_success_or_an_unrelated_exit(self):
        for code in (0, 1, 255):
            with self.subTest(code=code):
                self.assertEqual(monitor(bytes([0, code]), -signal.SIGKILL), 128 + signal.SIGKILL)

    def test_status_pipe_never_uses_a_closed_standard_stream(self):
        wrapper = """
import os, runpy, sys
scope = runpy.run_path(sys.argv[1])
for fd in range(3):
    if int(sys.argv[2]) & (1 << fd):
        os.close(fd)
try:
    code = scope["run_scope"]([sys.executable, "-B", "-c", sys.argv[3]], [])
except scope["Deferred"]:
    sys.exit(os.EX_TEMPFAIL)
sys.exit(code)
"""
        started = """
import os, sys
fd = int(sys.argv[1])
assert fd > 2
os.write(fd, bytes([0]))
sys.exit(7)
"""
        rejected = """
import os, sys
try:
    os.write(2, b"systemd did not start the scope")
except OSError:
    pass
sys.exit(1)
"""
        for mask in range(1, 8):
            for child, expected in ((started, 7), (rejected, os.EX_TEMPFAIL)):
                with self.subTest(mask=mask, expected=expected):
                    result = subprocess.run([sys.executable, "-B", "-c", wrapper, str(LAUNCHER), str(mask), child],
                                            capture_output=True, timeout=5)
                    self.assertEqual(result.returncode, expected, result.stderr)

    def test_signal_forwarding_delivers_first_signal_once_and_handles_early_signal(self):
        import tempfile

        wrapper = """
import os, runpy, signal, subprocess, sys, threading, time
scope = runpy.run_path(sys.argv[1])
mode, ready_path, seen_path = sys.argv[2], sys.argv[3], sys.argv[4]
child = '''
import os, signal, sys, time
fd = int(sys.argv[1])
ready_path, seen_path = sys.argv[2], sys.argv[3]
received = []
def on_sig(sig, _frame):
    received.append(sig)
    if len(received) == 1:
        open(seen_path, "wb").close()
signal.signal(signal.SIGTERM, on_sig)
signal.signal(signal.SIGINT, on_sig)
os.write(fd, bytes([0]))
open(ready_path, "wb").close()
deadline = time.monotonic() + 5
while not received and time.monotonic() < deadline:
    time.sleep(0.01)
time.sleep(0.1)
sys.exit(10 + len(received) * 10 + (received[0] if received else 0))
'''
if mode == "running":
    def wait_for(path, timeout=5):
        deadline = time.monotonic() + timeout
        while not os.path.exists(path) and time.monotonic() < deadline:
            time.sleep(0.01)
        return os.path.exists(path)
    def send_twice():
        if not wait_for(ready_path):
            return
        os.kill(os.getpid(), signal.SIGTERM)
        if not wait_for(seen_path):
            return
        os.kill(os.getpid(), signal.SIGINT)
    threading.Thread(target=send_twice, daemon=True).start()
    code = scope["run_scope"]([sys.executable, "-B", "-c", child], [ready_path, seen_path])
else:
    real_popen = subprocess.Popen
    def popen_with_early_signal(*args, **kwargs):
        os.kill(os.getpid(), signal.SIGTERM)
        return real_popen(*args, **kwargs)
    subprocess.Popen = popen_with_early_signal
    code = scope["run_scope"]([sys.executable, "-B", "-c", child], [ready_path, seen_path])
sys.exit(code)
"""
        for mode in ("running", "early"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                ready_path = os.path.join(tmp, "ready")
                seen_path = os.path.join(tmp, "seen")
                result = subprocess.run(
                    [sys.executable, "-B", "-c", wrapper, str(LAUNCHER), mode, ready_path, seen_path],
                    capture_output=True, text=True, timeout=10,
                )
                expected = {20 + signal.SIGTERM} if mode == "running" else {20 + signal.SIGTERM, 128 + signal.SIGTERM}
                self.assertIn(result.returncode, expected, result.stderr)

    def test_blocking_read_on_empty_pipe_treated_as_not_started(self):
        from unittest.mock import patch
        real_read = os.read

        def blocking_status_read(fd, n):
            if n == 3:
                raise BlockingIOError
            return real_read(fd, n)

        with patch.object(os, "read", side_effect=blocking_status_read):
            with self.assertRaisesRegex(scope["Deferred"], "systemd did not start"):
                scope["run_scope"]([sys.executable, "-B", "-c", "import sys; sys.exit(0)"], [])
