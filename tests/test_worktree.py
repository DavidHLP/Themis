import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


CHECK = Path(__file__).resolve().parents[1] / "scripts/check-worktree"


class WorktreeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.env = {"HOME": temp.name, "PATH": os.defpath, "GIT_CONFIG_NOSYSTEM": "1"}

    def check(self, target, state, *args, **env):
        result = subprocess.run([sys.executable, "-IB", str(CHECK), str(target), *args],
                                env=dict(self.env, **env), text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, int(state == "unverified"), result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["state"], state)
        return data

    def test_loose_files_do_not_invoke_git(self):
        self.check(self.root, "no_marker", PATH="")
        self.check(self.root, "unverified", GIT_DIR="elsewhere")
        (self.root / ".git").mkdir()
        self.check(self.root, "unverified", "--absent-before-sandbox", str(self.root))

    def test_nested_unborn_and_gitfile(self):
        for sibling, options in (("app", []), ("linked", ["--separate-git-dir", str(self.root / "data")])):
            repo = self.root / sibling
            subprocess.run(["git", "init", "-q", "--template=", *options, str(repo)],
                           check=True, env=self.env, timeout=10)
            (repo / "sub").mkdir()
            self.assertEqual(Path(self.check(repo / "sub", "worktree")["root"]), repo)

    def test_do_not_escape_or_mask_a_broken_nested_checkout(self):
        subprocess.run(["git", "init", "-q", "--template=", str(self.root)], check=True, env=self.env)
        child = self.root / "isolated"
        child.mkdir()
        self.check(child, "no_marker", "--boundary", str(child), PATH="")
        self.check(self.root, "unverified", "--boundary", str(child))
        (child / ".git").write_text("gitdir: missing\n")
        self.check(child, "unverified")

    @unittest.skipUnless(hasattr(os, "statvfs"), "requires mount flags")
    def test_placeholder_needs_all_four_signals(self):
        probe = runpy.run_path(str(CHECK))["inspect_checkout"]
        marker = self.root / ".git"
        marker.mkdir()
        with patch.dict(os.environ, self.env, clear=True), patch.object(Path, "is_mount", return_value=True), \
                patch("os.statvfs") as fs:
            fs.return_value.f_flag = os.ST_RDONLY
            self.assertEqual(probe(self.root, set())["state"], "unverified")
            self.assertEqual(probe(self.root, {self.root})["state"], "no_marker")
            fs.return_value.f_flag = 0
            self.assertEqual(probe(self.root, {self.root})["state"], "unverified")
            fs.return_value.f_flag = os.ST_RDONLY
            (marker / "partial").touch()
            self.assertEqual(probe(self.root, {self.root})["state"], "unverified")
