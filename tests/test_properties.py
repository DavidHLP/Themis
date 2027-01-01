from pathlib import Path
import json
import os
import random
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
COMMIT_POLICY_SCRIPT = ROOT / "scripts/check-commit-policy"
SUBAGENT_MODEL_SCRIPT = ROOT / "scripts/check-subagent-model"
GRANTS_SCRIPT = ROOT / "scripts/check-grants"
WORKTREE_SCRIPT = ROOT / "scripts/check-worktree"
RUN_LIM_SCRIPT = ROOT / "scripts/run-lim"

COMMIT_POLICY = runpy.run_path(str(COMMIT_POLICY_SCRIPT))
SUBAGENT_MODEL = runpy.run_path(str(SUBAGENT_MODEL_SCRIPT))
SCOPE = runpy.run_path(str(RUN_LIM_SCRIPT))

SEED = 20270101


def _rand_case(rng, text):
    return "".join(ch.upper() if rng.random() < 0.5 else ch.lower() for ch in text)


class CommitMetadataPropertyTests(unittest.TestCase):
    def test_valid_human_commits_with_mixed_case_and_folded_trailers_pass(self):
        rng = random.Random(SEED)
        first_names = ["Jane", "David", "Mei-Ling", "O'Connor", "Alex", "Renee", "Sora"]
        last_names = ["Doe", "HLP", "Chen", "Smith-Jones", "Kowalski", "Tanaka", "Patel"]
        domains = ["example.com", "users.noreply.github.com", "163.com", "acme.org"]
        trailer_keys = ["Reviewed-by", "Acked-by", "Tested-by", "Co-authored-by"]

        for i in range(40):
            an = _rand_case(rng, f"{rng.choice(first_names)} {rng.choice(last_names)}")
            ae = f"user{i}@{rng.choice(domains)}"
            cn = _rand_case(rng, f"{rng.choice(first_names)} {rng.choice(last_names)}")
            ce = f"committer{i}@{rng.choice(domains)}"

            lines = [f"Fix edge case #{i}", "", f"Body detail {i}."]
            if rng.random() < 0.5:
                lines.append("")
                lines.append(
                    f"{an} defined the requirements, shaped the design, and made key decisions, "
                    "while AI assisted with implementation and testing."
                )
            lines.append("")

            # Add 0..2 extra trailers, some folded across lines and with mixed-case keys.
            for j in range(rng.randint(0, 2)):
                key = _rand_case(rng, rng.choice(trailer_keys))
                partner = f"{rng.choice(first_names)} {rng.choice(last_names)}"
                p_email = f"partner{i}_{j}@{rng.choice(domains)}"
                if rng.random() < 0.5:
                    lines.append(f"{key}: {partner}\n  <{p_email}>")
                else:
                    lines.append(f"{key}: {partner} <{p_email}>")

            lines.append(f"Signed-off-by: {an} <{ae}>")
            message = "\n".join(lines) + "\n"
            with self.subTest(case=i):
                self.assertEqual(
                    COMMIT_POLICY["validate_commit_metadata"](an, ae, cn, ce, message),
                    [],
                )

    def test_ai_authorship_and_bad_disclosure_always_rejected(self):
        rng = random.Random(SEED + 1)
        ai_names = [
            "Claude", "Claude Code", "Codex CLI", "OpenAI Codex",
            "Gemini CLI", "GitHub Copilot", "Cursor Agent", "Aider", "dependabot[bot]",
        ]
        ai_emails = [
            "bot@anthropic.com", "noreply@openai.com", "claude@example.com",
            "codex@example.com", "cursoragent@example.com", "dev[bot]@users.noreply.github.com",
        ]

        for i in range(40):
            mode = i % 5
            an, ae = "Jane Doe", "jane@example.com"
            cn, ce = "Jane Doe", "jane@example.com"
            msg = "Change\n\nSigned-off-by: Jane Doe <jane@example.com>\n"

            if mode == 0:
                an = _rand_case(rng, rng.choice(ai_names))
            elif mode == 1:
                ce = _rand_case(rng, rng.choice(ai_emails))
            elif mode == 2:
                bad_name = _rand_case(rng, rng.choice(ai_names))
                bad_email = rng.choice(ai_emails)
                msg = (
                    f"Change\n\nCo-authored-by: {bad_name} <{bad_email}>\n"
                    "Signed-off-by: Jane Doe <jane@example.com>\n"
                )
            elif mode == 3:
                # Disclosure placed after Signed-off-by trailer.
                msg = (
                    "Change\n\nSigned-off-by: Jane Doe <jane@example.com>\n"
                    "Jane Doe defined the requirements, shaped the design, and made key decisions, "
                    "while AI assisted with implementation and testing.\n"
                )
            else:
                # Missing final Signed-off-by trailer.
                msg = "Change\n\nReviewed-by: Bob Lee <bob@example.com>\n"

            with self.subTest(case=i, mode=mode):
                errors = COMMIT_POLICY["validate_commit_metadata"](an, ae, cn, ce, msg)
                self.assertTrue(errors, f"expected rejection for mode={mode}")

    def test_check_commit_policy_cli_read_only_allow_and_reject(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", repo], check=True)
            subprocess.run(["git", "-C", repo, "config", "user.name", "Jane Doe"], check=True)
            subprocess.run(["git", "-C", repo, "config", "user.email", "jane@example.com"], check=True)
            hooks_before = sorted(p.name for p in (repo / ".git/hooks").iterdir())

            (repo / "hello.txt").write_text("hi\n", encoding="utf-8")
            subprocess.run(["git", "-C", repo, "add", "hello.txt"], check=True)
            subprocess.run(
                ["git", "-C", repo, "commit", "-q", "--signoff", "-m", "Add greeting"],
                check=True,
            )

            ok = subprocess.run(
                [sys.executable, str(COMMIT_POLICY_SCRIPT), "--repo", str(repo), "--commit", "HEAD"],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("OK HEAD", ok.stdout)

            # Draft message file validation: allow and reject.
            good_msg = repo / "good.msg"
            good_msg.write_text("Draft\n\nSigned-off-by: Jane Doe <jane@example.com>\n", encoding="utf-8")
            res_good = subprocess.run(
                [sys.executable, str(COMMIT_POLICY_SCRIPT), "--repo", str(repo), "--message-file", str(good_msg)],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(res_good.returncode, 0, res_good.stderr)

            bad_msg = repo / "bad.msg"
            bad_msg.write_text("Draft without signoff\n", encoding="utf-8")
            res_bad = subprocess.run(
                [sys.executable, str(COMMIT_POLICY_SCRIPT), "--repo", str(repo), "--message-file", str(bad_msg)],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(res_bad.returncode, 1)
            self.assertIn("missing final Signed-off-by", res_bad.stderr)

            # Confirm strictly read-only: no hooks added or changed.
            hooks_after = sorted(p.name for p in (repo / ".git/hooks").iterdir())
            self.assertEqual(hooks_before, hooks_after)


    def _draft_identity_fixture(self, tmp):
        repo = Path(tmp)
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_") and k != "EMAIL"}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        subprocess.run(["git", "init", "-q", repo], check=True, env=env)
        message = repo / "draft.msg"
        message.write_text("Draft\n\nSigned-off-by: Jane Doe <jane@example.com>\n", encoding="utf-8")
        return repo, message, env

    def test_draft_rejects_ai_committer_despite_human_author_override(self):
        cases = [
            ({"user.name": "Codex", "user.email": "codex@openai.com"}, {}),
            ({"user.name": "Jane Doe", "user.email": "jane@example.com",
              "committer.name": "Codex", "committer.email": "codex@openai.com"}, {}),
            ({"user.name": "Jane Doe", "user.email": "jane@example.com",
              "committer.name": "Bob Lee", "committer.email": "bob@example.com"},
             {"GIT_COMMITTER_NAME": "Codex", "GIT_COMMITTER_EMAIL": "codex@openai.com"}),
        ]
        for config, extra in cases:
            with self.subTest(config=config, env=extra), tempfile.TemporaryDirectory() as tmp:
                repo, message, env = self._draft_identity_fixture(tmp)
                for key, value in config.items():
                    subprocess.run(["git", "-C", repo, "config", key, value], check=True, env=env)
                env.update(extra)
                draft = subprocess.run(
                    [sys.executable, str(COMMIT_POLICY_SCRIPT), "--repo", str(repo),
                     "--message-file", str(message), "--author-name", "Jane Doe",
                     "--author-email", "jane@example.com"],
                    capture_output=True, text=True, timeout=10, env=env,
                )
                self.assertEqual(draft.returncode, 1, draft.stdout + draft.stderr)
                self.assertIn("AI identity in committer: Codex <codex@openai.com>", draft.stderr)

                commit_env = dict(env, GIT_AUTHOR_NAME="Jane Doe", GIT_AUTHOR_EMAIL="jane@example.com")
                subprocess.run(
                    ["git", "-C", repo, "-c", "commit.gpgsign=false", "commit", "--allow-empty",
                     "-q", "-F", str(message)],
                    check=True, env=commit_env, capture_output=True,
                )
                committed = subprocess.run(
                    [sys.executable, str(COMMIT_POLICY_SCRIPT), "--repo", str(repo), "--commit", "HEAD"],
                    capture_output=True, text=True, timeout=10, env=env,
                )
                self.assertEqual(committed.returncode, 1, committed.stdout + committed.stderr)
                self.assertIn("AI identity in committer: Codex <codex@openai.com>", committed.stderr)

    def test_draft_resolves_author_and_committer_independently(self):
        human = {"user.name": "Jane Doe", "user.email": "jane@example.com"}
        ai = {"user.name": "Codex", "user.email": "codex@openai.com"}
        author = ["--author-name", "Jane Doe", "--author-email", "jane@example.com"]
        committer = ["--committer-name", "Bob Lee", "--committer-email", "bob@example.com"]
        env_ai_committer = {"GIT_COMMITTER_NAME": "Codex", "GIT_COMMITTER_EMAIL": "codex@openai.com"}
        cases = [
            ("configured humans", human, {}, author, []),
            ("configured humans without overrides", human, {}, [], []),
            ("role config humans", dict(ai, **{
                "author.name": "Jane Doe", "author.email": "jane@example.com",
                "committer.name": "Bob Lee", "committer.email": "bob@example.com",
            }), {}, [], []),
            ("environment humans", ai, {
                "GIT_AUTHOR_NAME": "Jane Doe", "GIT_AUTHOR_EMAIL": "jane@example.com",
                "GIT_COMMITTER_NAME": "Bob Lee", "GIT_COMMITTER_EMAIL": "bob@example.com",
            }, [], []),
            ("explicit committer overrides AI config", ai, {}, author + committer, []),
            ("explicit committer overrides AI environment", human, env_ai_committer,
             author + committer, []),
            ("author environment AI", human,
             {"GIT_AUTHOR_NAME": "Codex", "GIT_AUTHOR_EMAIL": "codex@openai.com"},
             [], ["AI identity in author: Codex <codex@openai.com>"]),
            ("author config AI", dict(human, **{
                "author.name": "Codex", "author.email": "codex@openai.com",
            }), {}, [], ["AI identity in author: Codex <codex@openai.com>"]),
            ("explicit AI committer", human, {},
             author + ["--committer-name", "Codex", "--committer-email", "codex@openai.com"],
             ["AI identity in committer: Codex <codex@openai.com>"]),
            ("partial committer override keeps AI name", ai, {},
             author + ["--committer-email", "bob@example.com"],
             ["AI identity in committer: Codex <bob@example.com>"]),
            ("unconfigured all explicit", {}, {}, author + committer, []),
            ("unconfigured author only", {}, {}, author,
             ["blank committer name", "blank committer email"]),
            ("unconfigured", {}, {}, [],
             ["blank author name", "blank author email", "blank committer name", "blank committer email"]),
            ("partial committer override with missing configured email", {"user.name": "Codex"}, {},
             author + ["--committer-email", "bob@example.com"],
             ["AI identity in committer: Codex <bob@example.com>"]),
        ]
        for label, config, extra, flags, errors in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                repo, message, env = self._draft_identity_fixture(tmp)
                for key, value in config.items():
                    subprocess.run(["git", "-C", repo, "config", key, value], check=True, env=env)
                env.update(extra)
                result = subprocess.run(
                    [sys.executable, str(COMMIT_POLICY_SCRIPT), "--repo", str(repo),
                     "--message-file", str(message), *flags],
                    capture_output=True, text=True, timeout=10, env=env,
                )
                output = result.stdout + result.stderr
                if errors:
                    self.assertEqual(result.returncode, 1, output)
                    for error in errors:
                        self.assertIn(error, result.stderr)
                else:
                    self.assertEqual(result.returncode, 0, output)
                    self.assertEqual(result.stdout, f"OK {message}\n")


class ScopeProtocolPropertyTests(unittest.TestCase):
    def test_truncated_or_forged_status_markers_never_succeed(self):
        rng = random.Random(SEED + 2)
        helper = (
            "import os, signal, sys\n"
            "fd, payload_hex, mode = sys.argv[1:]\n"
            "payload = bytes.fromhex(payload_hex)\n"
            "if payload:\n"
            "    os.write(int(fd), payload)\n"
            "if mode == 'sigkill':\n"
            "    os.kill(os.getpid(), signal.SIGKILL)\n"
            "sys.exit(0)\n"
        )
        # 1. Without a leading NUL start marker (b"\0"), even exit 0 must raise Deferred.
        non_start_payloads = [b"", b"X", b"OK", b"\x01", b"\x01\x00", b"START"]
        for _ in range(20):
            length = rng.randint(1, 8)
            first = rng.randint(1, 255)
            rest = bytes(rng.randint(0, 255) for _ in range(length - 1))
            non_start_payloads.append(bytes([first]) + rest)

        for i, payload in enumerate(non_start_payloads):
            with self.subTest(phase="no-start", case=i, payload=payload):
                with self.assertRaisesRegex(SCOPE["Deferred"], "systemd did not start"):
                    SCOPE["run_scope"](
                        [sys.executable, "-B", "-c", helper],
                        [payload.hex(), "exit0"],
                    )

        # 2. On SIGKILL, forged/truncated stop reports (including b"\0\0" claiming exit 0) must never return 0.
        sigkill_payloads = [b"", b"\x00", b"\x00\x00", b"\x00\x01", b"\x00\x00\x00", b"\x00OK"]
        for _ in range(20):
            length = rng.randint(1, 6)
            raw = b"\x00" + bytes(rng.randint(0, 255) for _ in range(length))
            sigkill_payloads.append(raw)

        for i, payload in enumerate(sigkill_payloads):
            with self.subTest(phase="sigkill", case=i, payload=payload):
                try:
                    code = SCOPE["run_scope"](
                        [sys.executable, "-B", "-c", helper],
                        [payload.hex(), "sigkill"],
                    )
                except SCOPE["Deferred"]:
                    continue
                self.assertNotEqual(code, 0, f"SIGKILL payload {payload!r} must never succeed")


class WorktreeAndLocalFilePropertyTests(unittest.TestCase):
    def test_random_git_env_overrides_always_unverified(self):
        rng = random.Random(SEED + 3)
        git_vars = [
            "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR",
            "GIT_CEILING_DIRECTORIES", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", repo], check=True)
            for i in range(20):
                chosen = rng.sample(git_vars, k=rng.randint(1, 3))
                env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
                for var in chosen:
                    env[var] = "1" if var == "GIT_CONFIG_COUNT" else "/tmp/override"
                res = subprocess.run(
                    [sys.executable, str(WORKTREE_SCRIPT), str(repo)],
                    capture_output=True, text=True, env=env, timeout=5,
                )
                with self.subTest(case=i, vars=chosen):
                    self.assertEqual(res.returncode, 1)
                    self.assertEqual(json.loads(res.stdout), {"state": "unverified"})

    def test_local_file_safety_checks_fail_closed_and_never_grant(self):
        rng = random.Random(SEED + 4)
        unsafe_modes = [0o602, 0o620, 0o622, 0o642, 0o660, 0o664, 0o666]

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", root], check=True)
            (root / "SYSTEM.md").touch()
            (root / "scripts").mkdir()
            (root / "rules").mkdir()
            checker = root / "scripts/check-grants"
            shutil.copy(GRANTS_SCRIPT, checker)
            (root / ".gitignore").write_text(
                "/AUTHORIZATION.local.md\n/USER.local.md\n/rules/*.local.md\n",
                encoding="utf-8",
            )

            # Empty (no local files yet) succeeds cleanly with empty output.
            res = subprocess.run(
                [sys.executable, str(checker), "--check-local-files"],
                capture_output=True, text=True, timeout=5,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(res.stdout, "")

            # Valid USER.local.md and rules/*.local.md succeed and NEVER print grant names.
            user_local = root / "USER.local.md"
            user_local.write_text("github-v1\nlinear-v1\n", encoding="utf-8")
            user_local.chmod(0o600)
            rule_local = root / "rules/custom.local.md"
            rule_local.write_text("notion-v1\n", encoding="utf-8")
            rule_local.chmod(0o600)

            res_ok = subprocess.run(
                [sys.executable, str(checker), "--check-local-files"],
                capture_output=True, text=True, timeout=5,
                env=dict(os.environ, GIT_DIR=str(ROOT / ".git")),
            )
            self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
            self.assertEqual(res_ok.stdout.splitlines(), ["USER.local.md", "rules/custom.local.md"])
            for grant in ("github-v1", "linear-v1", "notion-v1"):
                self.assertNotIn(grant, res_ok.stdout)

            # Default grant mode still fails closed when AUTHORIZATION.local.md is absent.
            res_no_grant = subprocess.run(
                [sys.executable, str(checker)],
                capture_output=True, text=True, timeout=5,
            )
            self.assertNotEqual(res_no_grant.returncode, 0)
            self.assertEqual(res_no_grant.stdout, "")

            # Random unsafe permission masks on USER.local.md or rules/<rand>.local.md always fail closed.
            for i in range(15):
                mode = rng.choice(unsafe_modes)
                target = user_local if i % 2 == 0 else rule_local
                target.chmod(mode)
                try:
                    bad = subprocess.run(
                        [sys.executable, str(checker), "--check-local-files"],
                        capture_output=True, text=True, timeout=5,
                    )
                    with self.subTest(case=i, target=target.name, mode=oct(mode)):
                        self.assertNotEqual(bad.returncode, 0)
                        self.assertEqual(bad.stdout, "")
                finally:
                    target.chmod(0o600)

            # Symlinked local rule (including broken symlink) fails closed.
            broken = root / "rules/broken.local.md"
            broken.symlink_to(root / "does-not-exist.md")
            bad_link = subprocess.run(
                [sys.executable, str(checker), "--check-local-files"],
                capture_output=True, text=True, timeout=5,
            )
            self.assertNotEqual(bad_link.returncode, 0)
            self.assertEqual(bad_link.stdout, "")
            broken.unlink()

            # Tracked/indexed local file fails closed even if permissions are 0600.
            subprocess.run(["git", "-C", root, "add", "-f", "rules/custom.local.md"], check=True)
            bad_tracked = subprocess.run(
                [sys.executable, str(checker), "--check-local-files"],
                capture_output=True, text=True, timeout=5,
            )
            self.assertNotEqual(bad_tracked.returncode, 0)
            self.assertEqual(bad_tracked.stdout, "")


class SubagentModelPropertyTests(unittest.TestCase):
    def test_banned_model_aliases_rejected_and_allowed_models_preserved(self):
        rng = random.Random(SEED + 5)
        banned_bases = sorted(SUBAGENT_MODEL["load_banned_models"]())
        prefixes = ["", "openai/", "group/", "azure/", "openrouter/openai/"]
        suffixes = ["", "[1m]", "[200k]", "-preview", "-2026-12-01", ":latest", ":high", "@v1", "_fast"]

        for i in range(40):
            base = rng.choice(banned_bases)
            variant = base.replace("gpt-", "gpt") if rng.random() < 0.3 else base
            variant = variant.replace("-", "_") if rng.random() < 0.3 else variant
            candidate = f"{rng.choice(prefixes)}{_rand_case(rng, variant)}{rng.choice(suffixes)}"
            with self.subTest(case=i, candidate=candidate):
                self.assertTrue(SUBAGENT_MODEL["is_banned_model"](candidate))

        allowed_samples = [
            "gpt-6.3-astra",
            "openai/gpt-6.3-astra[1m]",
            "GPT-6.3-Astra-high",
            "group/deepseek-v4.1-flash[1m]",
            "group/glm-5.3-flash[1m]",
            "group/kimi-k3.1-pro[1m]",
            "group/minimax-m4[1m]",
            "group/glm-5.4[1m]",
        ]
        for model in allowed_samples:
            with self.subTest(allowed=model):
                self.assertFalse(SUBAGENT_MODEL["is_banned_model"](model))

    def test_check_subagent_model_cli_filter_and_verify(self):
        flt = subprocess.run(
            [
                sys.executable, str(SUBAGENT_MODEL_SCRIPT), "filter",
                "openai/gpt-6.2-astra", "gpt-6-luna:fast", "gpt-6.3-astra", "group/glm-5.4[1m]",
            ],
            capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(flt.returncode, 0, flt.stderr)
        self.assertEqual(flt.stdout.splitlines(), ["gpt-6.3-astra", "group/glm-5.4[1m]"])

        all_banned = subprocess.run(
            [sys.executable, str(SUBAGENT_MODEL_SCRIPT), "filter", "gpt-6-luna", "gpt-6.1-sol"],
            capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(all_banned.returncode, 1)
        self.assertEqual(all_banned.stdout, "")

        with tempfile.TemporaryDirectory() as tmp:
            good_json = Path(tmp) / "out.json"
            good_json.write_text(json.dumps({"ok": True}), encoding="utf-8")
            ok = subprocess.run(
                [
                    sys.executable, str(SUBAGENT_MODEL_SCRIPT), "verify",
                    "--returned-provider", "openai",
                    "--returned-model", "gpt-6.3-astra",
                    "--expected-provider", "openai",
                    "--expected-model", "gpt-6.3-astra",
                    "--expected-format", "json",
                    "--output-file", str(good_json),
                ],
                capture_output=True, text=True, timeout=5,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)

            bad_json = Path(tmp) / "bad.json"
            bad_json.write_text("{not-json", encoding="utf-8")
            fail = subprocess.run(
                [
                    sys.executable, str(SUBAGENT_MODEL_SCRIPT), "verify",
                    "--returned-provider", "openai",
                    "--returned-model", "gpt-6.2-astra",
                    "--expected-model", "gpt-6.3-astra",
                    "--expected-format", "json",
                    "--output-file", str(bad_json),
                ],
                capture_output=True, text=True, timeout=5,
            )
            self.assertEqual(fail.returncode, 1)
            self.assertIn("banned model", fail.stderr)
            self.assertIn("model mismatch", fail.stderr)
            self.assertIn("invalid json", fail.stderr)
