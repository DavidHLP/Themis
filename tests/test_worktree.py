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

    @unittest.skipUnless(hasattr(os, "statvfs"), "requires mount flags")
    def test_absent_placeholder_rejects_lexical_and_symlink_aliases(self):
        probe = runpy.run_path(str(CHECK))["inspect_checkout"]
        place = self.root / "place"
        place.mkdir()
        (place / ".git").mkdir()
        alias = self.root / "alias"
        alias.symlink_to(place)
        with patch.dict(os.environ, self.env, clear=True), patch.object(Path, "is_mount", return_value=True), \
                patch("os.statvfs") as fs:
            fs.return_value.f_flag = os.ST_RDONLY
            for bad in (f"{self.root}/./place", f"{self.root}//place", f"{place}/",
                        "place", str(alias), alias):
                with self.subTest(bad=bad):
                    self.assertEqual(probe(place, {bad})["state"], "unverified")
            self.assertEqual(probe(place, {str(place)})["state"], "no_marker")

    def test_config_override_env_and_symlinked_head_rejected_before_git(self):
        repo = self.root / "repo"
        subprocess.run(["git", "init", "-q", "--template=", str(repo)], check=True, env=self.env, timeout=10)
        # Complete valid GIT_CONFIG_COUNT override must be rejected by check-worktree, not just Git.
        self.check(repo, "unverified", GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="user.name", GIT_CONFIG_VALUE_0="x")
        self.check(repo, "unverified", GIT_CONFIG_PARAMETERS="'user.name=x'")
        self.check(repo, "worktree")

        # Symlinked .git/HEAD must be rejected by lstat before invoking git.
        target_head = self.root / "real_HEAD"
        (repo / ".git/HEAD").rename(target_head)
        (repo / ".git/HEAD").symlink_to(target_head)
        marker_log = self.root / "git_called"
        stub_dir = self.root / "bin"
        stub_dir.mkdir()
        stub_git = stub_dir / "git"
        stub_git.write_text(f"#!/bin/sh\necho called > {str(marker_log)!r}\necho {str(repo)!r}\n")
        stub_git.chmod(0o755)
        self.check(repo, "unverified", PATH=str(stub_dir))
        self.assertFalse(marker_log.exists(), "git must not be invoked when .git/HEAD is a symlink")

    def test_all_git_env_overrides_and_non_directory_targets(self):
        repo = self.root / "repo"
        subprocess.run(["git", "init", "-q", "--template=", str(repo)], check=True, env=self.env, timeout=10)
        for key in ("GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_CEILING_DIRECTORIES"):
            with self.subTest(env_key=key):
                self.check(repo, "unverified", **{key: str(self.root)})

        regular_file = self.root / "file.txt"
        regular_file.write_text("hi\n")
        self.check(regular_file, "unverified")
        self.check(self.root / "does-not-exist", "unverified")

        mod = runpy.run_path(str(CHECK))
        is_canon = mod["_is_canonical_raw_path"]
        self.assertTrue(is_canon("/"))
        self.assertFalse(is_canon(""))
        self.assertFalse(is_canon(str(self.root / "missing")))

    def test_symlinked_git_dir_missing_head_and_git_subprocess_failures(self):
        # Symlinked .git entry is rejected before invoking git.
        sym_repo = self.root / "sym_repo"
        sym_repo.mkdir()
        real_git = self.root / "real_git"
        real_git.mkdir()
        (real_git / "HEAD").write_text("ref: refs/heads/main\n")
        (sym_repo / ".git").symlink_to(real_git)
        self.check(sym_repo, "unverified")

        # .git directory missing HEAD is rejected.
        no_head = self.root / "no_head"
        (no_head / ".git").mkdir(parents=True)
        self.check(no_head, "unverified")

        # Stub git returning wrong toplevel or non-zero exit is rejected.
        repo = self.root / "repo"
        subprocess.run(["git", "init", "-q", "--template=", str(repo)], check=True, env=self.env, timeout=10)
        stub_dir = self.root / "stub_bin"
        stub_dir.mkdir()
        stub_git = stub_dir / "git"

        stub_git.write_text("#!/bin/sh\necho /wrong/path\n")
        stub_git.chmod(0o755)
        self.check(repo, "unverified", PATH=str(stub_dir))

        stub_git.write_text("#!/bin/sh\nexit 128\n")
        self.check(repo, "unverified", PATH=str(stub_dir))

        # Timeout from git rev-parse yields unverified.
        probe = runpy.run_path(str(CHECK))["inspect_checkout"]
        with patch.dict(os.environ, self.env, clear=True), \
                patch("subprocess.run", side_effect=subprocess.TimeoutExpired("git", 5)):
            self.assertEqual(probe(repo, set())["state"], "unverified")
