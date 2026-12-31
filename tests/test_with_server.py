"""Tests for skills/webapp-testing/scripts/with_server.py."""

import contextlib
import importlib.util
import io
from pathlib import Path
import socket
import subprocess
import sys
import unittest
from unittest.mock import MagicMock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "skills/webapp-testing/scripts/with_server.py"
spec = importlib.util.spec_from_file_location("with_server", SCRIPT)
with_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(with_server)


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def tcp_server_command(port):
    code = (
        "import signal, socket, sys\n"
        "s = socket.socket()\n"
        "s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)\n"
        f"s.bind(('127.0.0.1', {port}))\n"
        "s.listen(5)\n"
        "signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))\n"
        "while True:\n"
        "    conn, _ = s.accept()\n"
        "    conn.close()\n"
    )
    return f'exec {sys.executable} -B -c "{code}"'


class WithServerTests(unittest.TestCase):
    def assert_port_closed(self, port):
        with self.assertRaises(OSError):
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                pass

    def test_is_server_ready_true_when_listening_and_false_on_timeout(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            sock.listen(1)
            port = sock.getsockname()[1]
            self.assertTrue(with_server.is_server_ready(port, timeout=2))
        self.assertFalse(with_server.is_server_ready(port, timeout=0.05))

    def test_single_server_lifecycle_and_exit_code_propagation(self):
        for expected_exit in (0, 7):
            with self.subTest(expected_exit=expected_exit):
                port = free_port()
                probe = (
                    f"import socket, sys; "
                    f"socket.create_connection(('127.0.0.1', {port}), timeout=1).close(); "
                    f"sys.exit({expected_exit})"
                )
                result = subprocess.run(
                    [sys.executable, "-B", str(SCRIPT),
                     "--server", tcp_server_command(port), "--port", str(port),
                     "--timeout", "5", "--", sys.executable, "-B", "-c", probe],
                    capture_output=True, text=True, timeout=15,
                )
                self.assertEqual(result.returncode, expected_exit, result.stderr)
                self.assert_port_closed(port)

    def test_multiple_servers_and_command_without_double_dash(self):
        p1, p2 = free_port(), free_port()
        probe = (
            f"import socket; "
            f"socket.create_connection(('127.0.0.1', {p1}), timeout=1).close(); "
            f"socket.create_connection(('127.0.0.1', {p2}), timeout=1).close()"
        )
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT),
             "--server", tcp_server_command(p1), "--port", str(p1),
             "--server", tcp_server_command(p2), "--port", str(p2),
             "--timeout", "5", sys.executable, "-B", "-c", probe],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_port_closed(p1)
        self.assert_port_closed(p2)

    def test_argument_validation_errors(self):
        no_cmd = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--server", "true", "--port", "1"],
            capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(no_cmd.returncode, 1)
        self.assertIn("No command specified", no_cmd.stdout)

        mismatch = subprocess.run(
            [sys.executable, "-B", str(SCRIPT),
             "--server", "true", "--server", "true", "--port", "1", "--", "true"],
            capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(mismatch.returncode, 1)
        self.assertIn("must match", mismatch.stdout)

    def test_timeout_failure_cleans_up_previously_started_servers(self):
        p1, p2 = free_port(), free_port()
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT),
             "--server", tcp_server_command(p1), "--port", str(p1),
             "--server", f"{sys.executable} -B -c ''", "--port", str(p2),
             "--timeout", "1", "--", sys.executable, "-B", "-c", "pass"],
            capture_output=True, text=True, timeout=15,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(f"port {p2}", result.stderr)
        self.assert_port_closed(p1)

    def test_stubborn_server_escalates_from_terminate_to_kill(self):
        proc = MagicMock()
        proc.wait.side_effect = [subprocess.TimeoutExpired("srv", 5), 0]
        argv = ["with_server.py", "--server", "srv", "--port", "9999", "--", "cmd"]
        with contextlib.redirect_stdout(io.StringIO()), \
                patch.object(sys, "argv", argv), \
                patch.object(with_server.subprocess, "Popen", return_value=proc), \
                patch.object(with_server, "is_server_ready", return_value=True), \
                patch.object(with_server.subprocess, "run", return_value=subprocess.CompletedProcess(["cmd"], 0)):
            with self.assertRaises(SystemExit) as exited:
                with_server.main()
        self.assertEqual(exited.exception.code, 0)
        proc.terminate.assert_called_once_with()
        proc.kill.assert_called_once_with()
        self.assertEqual(proc.wait.call_count, 2)


if __name__ == "__main__":
    unittest.main()
