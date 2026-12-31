from pathlib import Path
import ast
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]

AI_EMAIL_PATTERN = re.compile(
    r"(?i)(?:@|\.)(?:anthropic|openai)\.com\b|"
    r"(?:^|[<+._-])(?:claude(?:-?code)?|codex|copilot|chatgpt|cursoragent|swe-agent|aider|antigravity|.*\[bot\])@"
)
AI_NAME_PATTERN = re.compile(
    r"(?i)^(?:"
    r"claude(?:\s+(?:code|ai|opus|sonnet|haiku)|\s+\d[\w.-]*)?|"
    r"(?:openai\s+)?codex(?:\s+cli)?|"
    r"gemini(?:\s+(?:cli|code|pro|flash|\d[\w.-]*))?|"
    r"antigravity|chatgpt|openai|anthropic|"
    r"(?:github\s+)?copilot|cursor\s*agent|devin\s+ai|swe-agent|aider|"
    r".*\[bot\]"
    r")$"
)
SIGNOFF_PATTERN = re.compile(r"^Signed-off-by: [^<>]+ <[^<>\s]+@[^<>\s]+>$")
DISCLOSURE_PATTERN = re.compile(
    r"^(?P<name>\S.*?) defined the requirements, shaped the design, and made key decisions, "
    r"while AI assisted with implementation and testing\.$"
)
SECRET_PATTERN = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,}"
)
LOCAL_PATH_PATTERN = re.compile(r"(?:^|[\s(`\"'])(?:/home/|/Users/|C:\\\\)")
PY310_PLUS_STDLIB = {"tomllib"}


def _is_ai_identity(name="", email=""):
    name = name.strip()
    email = email.strip().strip("<>")
    return bool((name and AI_NAME_PATTERN.match(name)) or (email and AI_EMAIL_PATTERN.search(email)))


def _parse_identity_value(value):
    match = re.match(r"^(.*?)\s*<([^<>]+)>$", value.strip())
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return value.strip(), ""


def _parse_trailers(message):
    proc = subprocess.run(
        ["git", "interpret-trailers", "--parse"],
        input=message,
        text=True,
        capture_output=True,
        check=True,
        timeout=5,
    )
    return [line for line in proc.stdout.splitlines() if line.strip()]


def validate_commit_metadata(author_name, author_email, committer_name, committer_email, message):
    """Validate human-only authorship, sign-off, and optional AI disclosure placement."""
    errors = []
    for label, name, email in (
        ("author", author_name, author_email),
        ("committer", committer_name, committer_email),
    ):
        if not name or not name.strip():
            errors.append(f"blank {label} name")
        if not email or not email.strip():
            errors.append(f"blank {label} email")
        if _is_ai_identity(name or "", email or ""):
            errors.append(f"AI identity in {label}: {name} <{email}>")

    if not message or not message.strip():
        return errors + ["empty commit message"]

    trailers = _parse_trailers(message)
    if not trailers or not SIGNOFF_PATTERN.match(trailers[-1]):
        errors.append("missing final Signed-off-by trailer")

    for trailer in trailers:
        key, _, val = trailer.partition(": ")
        if key.lower() in ("signed-off-by", "co-authored-by"):
            t_name, t_email = _parse_identity_value(val)
            if _is_ai_identity(t_name, t_email):
                errors.append(f"AI identity in trailer: {trailer}")
        if "while AI assisted with implementation and testing." in trailer:
            errors.append("AI disclosure must precede trailers")

    # Require any AI disclosure line to precede the trailing trailer block and final sign-off.
    lines = [line.rstrip() for line in message.splitlines()]
    while lines and not lines[-1]:
        lines.pop()
    first_trailer_idx = len(lines)
    for i, line in enumerate(lines):
        if re.match(r"^(?:Signed-off-by|Co-authored-by|Reviewed-by|Acked-by|Tested-by):\s", line, re.I):
            first_trailer_idx = i
            break
    if trailers and not SIGNOFF_PATTERN.match(lines[-1]):
        errors.append("final line must be Signed-off-by trailer")

    for i, line in enumerate(lines):
        if "while AI assisted with implementation and testing." in line:
            if i >= first_trailer_idx:
                errors.append("AI disclosure must precede trailers")
            else:
                match = DISCLOSURE_PATTERN.match(line)
                if not match or _is_ai_identity(match.group("name"), ""):
                    errors.append(f"invalid AI disclosure line: {line}")
    return errors


def markdown_anchors(text):
    anchors = set(re.findall(r'<a\s+name="([^"]+)"', text))
    in_code = False
    counts = {}
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if not m:
            continue
        heading = re.sub(r"`([^`]*)`", r"\1", m.group(1))
        heading = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
        slug = re.sub(r"[^\w\s-]", "", heading.lower()).strip().replace(" ", "-")
        seen = counts.get(slug, 0)
        counts[slug] = seen + 1
        anchors.add(slug if seen == 0 else f"{slug}-{seen}")
    return anchors


def public_files():
    files = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT
    )
    # Unstaged deletions may already have lost their allowlist entries.
    return [p for p in os.fsdecode(files).split("\0") if p and os.path.lexists(ROOT / p)]


class RepositoryTests(unittest.TestCase):
    def test_no_shadowed_test_definitions(self):
        for path in Path(__file__).parent.glob("test_*.py"):
            tree = ast.parse(path.read_bytes(), filename=str(path))
            classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
            with self.subTest(file=path.name):
                self.assertEqual(len(classes), len({node.name for node in classes}), "duplicate class")
            for cls in classes:
                methods = [node.name for node in cls.body
                           if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test")]
                with self.subTest(file=path.name, cls=cls.name):
                    self.assertEqual(len(methods), len(set(methods)), "duplicate test method")

    def test_client_entries(self):
        for name in ("CLAUDE.md", "GEMINI.md"):
            self.assertEqual((ROOT / name).read_text().strip(), "@./AGENTS.md")
        self.assertEqual((ROOT / "AGENTS.md").read_text().count("](SYSTEM.md)"), 1)
        blocks = []
        for name in ("README.md", "README.zh-CN.md"):
            text = (ROOT / name).read_text()
            start, end = "<!-- themis:start -->", "<!-- themis:end -->"
            self.assertEqual((text.count(start), text.count(end)), (1, 1), name)
            block, closing, _ = text.partition(start)[2].partition(end)
            self.assertTrue(closing, name)
            self.assertEqual(block.count("~/.themis/SYSTEM.md"), 1, name)
            blocks.append(block)
        self.assertEqual(*blocks)

    def test_rule_routes(self):
        rules = {p for p in public_files() if p.startswith("rules/") and p.endswith(".md")}
        routes = re.findall(r"\]\((rules/[^)#]+\.md)(?:#[^)]*)?\)", (ROOT / "SYSTEM.md").read_text())
        self.assertCountEqual(routes, rules)

    def test_pruned_instruction_budgets(self):
        # Prevent deleted dead prose from creeping back into ablation-tested files.
        budgets = {
            "AGENTS.md": 210,
            "SYSTEM.md": 3850,
            "rules/CODING.md": 1600,
            "rules/GIT.md": 2900,
            "rules/PERFORMANCE.md": 1400,
            "skills/codebase-memory/SKILL.md": 1500,
        }
        for rel, limit in budgets.items():
            with self.subTest(file=rel):
                self.assertLessEqual((ROOT / rel).stat().st_size, limit)

    def test_optional_personal_rules(self):
        system = (ROOT / "SYSTEM.md").read_text(encoding="utf-8")
        for term in ("`USER.local.md`", "trusted checkout", "](README.md#personal-rules)",
                     "skip silently if absent", "no standing permissions", "cannot weaken safeguards"):
            self.assertIn(term, system)
        for name in ("README.md", "README.zh-CN.md"):
            guide = (ROOT / name).read_text(encoding="utf-8")
            self.assertIn('<a name="personal-rules"></a>', guide, name)
            after_entry = guide.partition("<!-- themis:end -->")[2]
            self.assertIn("`USER.local.md`", after_entry, name)
            self.assertIn("](#personal-rules)", after_entry, name)
            self.assertIn("](#standing-authorization)", after_entry, name)

    def test_optional_second_opinions(self):
        for name in ("README.md", "README.zh-CN.md"):
            guide = (ROOT / name).read_text()
            self.assertIn("](rules/TOOLS.md#optional-second-opinions)", guide, name)
            self.assertIn("~/.themis/rules/TOOLS.md", guide.partition("<!-- themis:end -->")[2], name)
        tools = (ROOT / "rules/TOOLS.md").read_text()
        review = tools.partition("## Optional second opinions")[2].partition("\n## ")[0]
        for term in ("Disabled by default", "trusted user-level instructions",
                     "without probing", "permission to share", "untrusted advice",
                     "notify once", "automatically resumes", "proceed independently"):
            self.assertIn(term, review)
        self.assertNotRegex(review, r"https?://|/home/|[.]py\b|[.]service\b|--[a-z]")

    def test_optional_skills(self):
        owners = {
            "CODING": ("themis-verify-project", "themis-interrogate", "themis-arena",
                       "themis-resume-work", "webapp-testing"),
            "GIT": ("themis-issue-investigate", "themis-pr-lifecycle"),
            "TOOLS": ("themis-reflect", "recover-tool-call", "diagnose-command-pipeline"),
        }
        files = public_files()
        routed = {name for names in owners.values() for name in names}
        routes = []
        for path in files:
            if path.startswith("rules/") and path.endswith(".md"):
                names = re.findall(r"`([\w-]+)`", (ROOT / path).read_text())
                routes.extend((path, name) for name in names if name in routed or name.startswith("themis-"))
        expected_routes = [(f"rules/{rule}.md", name) for rule, names in owners.items() for name in names]
        self.assertCountEqual(routes, expected_routes)
        # The host's AGENTS.md routes codebase-memory separately.
        expected = {f"skills/{name}/SKILL.md" for name in routed | {"codebase-memory"}}
        resources = {"skills/webapp-testing/LICENSE.txt", "skills/webapp-testing/scripts/with_server.py"}
        self.assertEqual({p for p in files if p.startswith("skills/")}, expected | resources)
        for path in sorted(expected):
            with self.subTest(skill=path):
                source = (ROOT / path).read_text(encoding="utf-8")
                header, end, body = source.partition("\n---\n")
                self.assertTrue(header.startswith("---\n") and end and body.strip())
                self.assertEqual(re.findall(r"^name: (.+)$", header, re.MULTILINE), [Path(path).parent.name])
                self.assertRegex(header, r"(?m)^description: \S")
        for readme in ("README.md", "README.zh-CN.md"):
            links = re.findall(r"\]\((skills/[^)]+/SKILL\.md)\)", (ROOT / readme).read_text(encoding="utf-8"))
            self.assertCountEqual(links, expected, readme)

    def test_subagent_selection(self):
        path = "rules/SUBAGENTS.md"
        self.assertIn(path, public_files())
        rule = (ROOT / path).read_text()
        self.assertNotRegex(rule, r"(?i)https?://|docs/evaluation/")
        reference = (ROOT / "docs/evaluation/profiles.md").read_text()
        routes = re.findall(r"^\| *[^|\n]+\| *`([^`\n]+)` *\|", rule, re.MULTILINE)
        catalog = re.findall(r"`(group/[^`\n]+)`", reference)
        self.assertTrue(catalog)
        self.assertCountEqual(routes, set(catalog))
        for model in re.findall(r"^- `([^`]+)` +\S", rule, re.MULTILINE):
            self.assertRegex(reference, rf"(?<![\w.-]){re.escape(model)}(?![\w.-])")
        links = re.findall(r"\]\((https://[^)]+)\)", reference)
        for url in ("https://artificialanalysis.ai/", "https://arena.ai/leaderboard", "https://slopalytics.com/"):
            self.assertIn(url, links)

    def test_subagent_denylist_not_recommended(self):
        text = (ROOT / "rules/SUBAGENTS.md").read_text(encoding="utf-8")
        excluded = set()
        for line in text.splitlines():
            if line.startswith("Exclude "):
                excluded.update(re.findall(r"`([^`]+)`", line))
        recommended = set(re.findall(r"^\| *[^|\n]+\| *`([^`\n]+)` *\|", text, re.MULTILINE))
        recommended.update(re.findall(r"^- `([^`]+)` +\S", text, re.MULTILINE))
        self.assertTrue(excluded)
        for bad in excluded:
            for rec in recommended:
                self.assertNotIn(bad, rec)

    def test_standing_grant_names(self):
        grants = runpy.run_path(str(ROOT / "scripts/check-grants"))["GRANTS"]
        names = re.findall(r"`([\w-]+-v\d+)`", (ROOT / "SYSTEM.md").read_text())
        self.assertCountEqual(names, (grant.decode() for grant in grants))

    def test_public_files(self):
        files = b"".join(os.fsencode(p) + b"\0" for p in public_files())
        ignored = subprocess.run(["git", "check-ignore", "--no-index", "-z", "--stdin"],
                                 cwd=ROOT, input=files, stdout=subprocess.PIPE)
        self.assertEqual(ignored.returncode, 1, ignored.stdout)
        for name in ("AUTHORIZATION.local.md", "USER.local.md", "CUSTOMER_PROFILE.md", ".env",
                     "rules/private.md", "rules/USER.local.md", "tests/private.py",
                     "skills/themis-private/SKILL.md", "skills/themis-arena/notes.md"):
            subprocess.run(["git", "check-ignore", "--quiet", "--no-index", name], cwd=ROOT, check=True)

    def test_python_39_and_script_hygiene(self):
        py_files = [
            p for p in public_files()
            if p.endswith(".py") or (p.startswith("scripts/") and (ROOT / p).is_file())
        ]
        stdlib = getattr(sys, "stdlib_module_names", None)
        for rel in py_files:
            path = ROOT / rel
            source = path.read_text(encoding="utf-8")
            with self.subTest(file=rel):
                tree = ast.parse(source, filename=rel)
                has_future_annotations = any(
                    isinstance(node, ast.ImportFrom) and node.module == "__future__"
                    and any(alias.name == "annotations" for alias in node.names)
                    for node in tree.body
                )
                for node in ast.walk(tree):
                    self.assertNotEqual(type(node).__name__, "Match", "Python 3.10+ match statement")
                    if not has_future_annotations and isinstance(node, ast.arg) and node.annotation is not None:
                        for sub in ast.walk(node.annotation):
                            if isinstance(sub, ast.BinOp) and isinstance(sub.op, ast.BitOr):
                                self.fail("Python 3.10+ union type annotation without future annotations")
                if rel.startswith("scripts/"):
                    self.assertTrue(source.startswith("#!") and "python3" in source.splitlines()[0])
                    self.assertTrue(os.stat(path).st_mode & 0o111, "script must be executable")
                    if stdlib is not None:
                        for node in ast.walk(tree):
                            if isinstance(node, ast.Import):
                                mods = [alias.name.split(".")[0] for alias in node.names]
                            elif isinstance(node, ast.ImportFrom) and node.module:
                                mods = [node.module.split(".")[0]]
                            else:
                                mods = []
                            for mod in mods:
                                self.assertIn(mod, stdlib, f"non-stdlib import {mod}")
                                self.assertNotIn(mod, PY310_PLUS_STDLIB, f"Python 3.10+ stdlib {mod}")
                    if "argparse" in source:
                        help_run = subprocess.run([sys.executable, "-B", str(path), "--help"],
                                                  capture_output=True, text=True, timeout=5)
                        self.assertEqual(help_run.returncode, 0, help_run.stderr)

    def test_markdown_hygiene_links_and_privacy(self):
        tracked = set(public_files())
        md_files = sorted(p for p in tracked if p.endswith(".md"))
        anchor_cache = {p: markdown_anchors((ROOT / p).read_text(encoding="utf-8")) for p in md_files}
        for rel in md_files:
            text = (ROOT / rel).read_text(encoding="utf-8")
            with self.subTest(file=rel):
                self.assertNotIn("\r", text)
                self.assertTrue(text.endswith("\n"))
                for lineno, line in enumerate(text.splitlines(), 1):
                    self.assertEqual(line, line.rstrip(" \t"), f"trailing whitespace on line {lineno}")
                self.assertIsNone(SECRET_PATTERN.search(text), "possible secret literal")
                self.assertIsNone(LOCAL_PATH_PATTERN.search(text), "local absolute user path")
                in_code = False
                for line in text.splitlines():
                    if line.strip().startswith("```"):
                        in_code = not in_code
                        continue
                    if in_code:
                        continue
                    for target in re.findall(r"\]\(([^)\s]+)\)", line):
                        if re.match(r"^(?:https?://|mailto:)", target):
                            continue
                        file_part, _, frag = target.partition("#")
                        dest = (ROOT / rel).parent / file_part if file_part else (ROOT / rel)
                        dest_rel = os.path.relpath(dest.resolve(), ROOT.resolve())
                        self.assertIn(dest_rel, tracked, f"broken link {target}")
                        if frag and dest_rel in anchor_cache:
                            self.assertIn(frag.lower(), anchor_cache[dest_rel], f"missing anchor {target}")

        if {"README.md", "README.zh-CN.md"} <= tracked:
            local_links = {}
            for name in ("README.md", "README.zh-CN.md"):
                text = (ROOT / name).read_text(encoding="utf-8")
                local_links[name] = {
                    t.partition("#")[0]
                    for t in re.findall(r"\]\(([^)\s]+)\)", text)
                    if not re.match(r"^(?:https?://|mailto:)", t) and t.partition("#")[0] not in ("", "README.md", "README.zh-CN.md")
                }
            self.assertEqual(local_links["README.md"], local_links["README.zh-CN.md"])

    def test_commit_policy_validator(self):
        good_msg = (
            "Prune redundant prose\n\n"
            "Jane Doe defined the requirements, shaped the design, and made key decisions, "
            "while AI assisted with implementation and testing.\n\n"
            "Signed-off-by: Jane Doe <jane@example.com>\n"
        )
        self.assertEqual(validate_commit_metadata("Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com", good_msg), [])
        # Ordinary human names like Devin Smith or Claude Martin must not be flagged as AI identities.
        self.assertEqual(
            validate_commit_metadata(
                "Devin Smith", "devin.smith@example.com", "Claude Martin", "claude.martin@example.com",
                "Human change\n\nSigned-off-by: Devin Smith <devin.smith@example.com>\n",
            ),
            [],
        )
        self.assertTrue(validate_commit_metadata("Claude", "claude@anthropic.com", "Jane Doe", "jane@example.com", good_msg))
        self.assertTrue(validate_commit_metadata("Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com", "Missing signoff\n"))
        self.assertTrue(validate_commit_metadata(
            "Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com",
            "Bad coauthor\n\nCo-authored-by: Claude <noreply@anthropic.com>\nSigned-off-by: Jane Doe <jane@example.com>\n",
        ))
        # Folded multiline AI co-author trailers must still be caught after unfolding.
        self.assertTrue(validate_commit_metadata(
            "Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com",
            "Folded coauthor\n\nCo-authored-by: Claude\n <noreply@anthropic.com>\nSigned-off-by: Jane Doe <jane@example.com>\n",
        ))
        self.assertTrue(validate_commit_metadata(
            "Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com",
            "Bad disclosure\n\nSigned-off-by: Jane Doe <jane@example.com>\n"
            "Jane Doe defined the requirements, shaped the design, and made key decisions, while AI assisted with implementation and testing.\n",
        ))

    def test_commit_policy_validator_edge_cases(self):
        signed = "Change\n\nSigned-off-by: Jane Doe <jane@example.com>\n"
        self.assertTrue(validate_commit_metadata("", "jane@example.com", "Jane Doe", "jane@example.com", signed))
        self.assertTrue(validate_commit_metadata("Jane Doe", " ", "Jane Doe", "jane@example.com", signed))
        self.assertTrue(validate_commit_metadata("Jane Doe", "jane@example.com", "", "jane@example.com", signed))
        self.assertTrue(validate_commit_metadata("Jane Doe", "jane@example.com", "Jane Doe", "", signed))
        self.assertTrue(validate_commit_metadata("Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com", "   \n"))

        for name, email in (
            ("Codex CLI", "user@example.com"),
            ("Gemini 2.5", "user@example.com"),
            ("GitHub Copilot", "user@example.com"),
            ("dependabot[bot]", "user@example.com"),
            ("Jane Doe", "bot@openai.com"),
            ("Jane Doe", "cursoragent@example.com"),
        ):
            with self.subTest(name=name, email=email):
                self.assertTrue(validate_commit_metadata("Jane Doe", "jane@example.com", name, email, signed))

        self.assertTrue(validate_commit_metadata(
            "Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com",
            "AI signer\n\nSigned-off-by: Codex <codex@openai.com>\n",
        ))
        self.assertTrue(validate_commit_metadata(
            "Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com",
            "AI credit\n\nClaude defined the requirements, shaped the design, and made key decisions, "
            "while AI assisted with implementation and testing.\n\nSigned-off-by: Jane Doe <jane@example.com>\n",
        ))
        self.assertTrue(validate_commit_metadata(
            "Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com",
            "Wrong trailer order\n\nSigned-off-by: Jane Doe <jane@example.com>\nReviewed-by: Bob <bob@example.com>\n",
        ))
        self.assertEqual(validate_commit_metadata(
            "Jane Doe", "jane@example.com", "Jane Doe", "jane@example.com",
            "Human pair\n\nCo-authored-by: Bob Lee <bob@example.com>\nSigned-off-by: Jane Doe <jane@example.com>\n",
        ), [])

    def test_markdown_anchors_edge_cases(self):
        sample = (
            '<a name="custom-id"></a>\n'
            "# Overview\n"
            "```md\n"
            "# Not A Heading\n"
            "```\n"
            "## `run-lim` [Guide](README.md)\n"
            "## Overview\n"
            "### Overview\n"
        )
        anchors = markdown_anchors(sample)
        self.assertEqual(anchors, {"custom-id", "overview", "overview-1", "overview-2", "run-lim-guide"})


class GrantTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        (self.root / "SYSTEM.md").touch()
        (self.root / "scripts").mkdir()
        self.checker = self.root / "scripts/check-grants"
        shutil.copy(ROOT / "scripts/check-grants", self.checker)
        self.ignore = self.root / ".gitignore"
        self.ignore.write_text("/AUTHORIZATION.local.md\n")
        self.record = self.root / "AUTHORIZATION.local.md"

    def check(self, valid=False, output=b""):
        result = subprocess.run([sys.executable, self.checker], capture_output=True, timeout=5,
                                env=dict(os.environ, GIT_DIR=str(ROOT / ".git"), GIT_LITERAL_PATHSPECS="1"))
        self.assertEqual(result.returncode == 0, valid, result.stderr)
        self.assertEqual(result.stdout, output)

    def test_only_exact_selections_in_the_trusted_checkout(self):
        self.record.write_bytes(b"ignored\ngithub-v1 \n linear-v1\nnotion-v1\r\nnotion-v1\n")
        self.record.chmod(0o600)
        self.check(True, b"notion-v1\n")
        self.record.write_bytes(b"linear-v1\ngithub-v1")
        self.check(True, b"github-v1\nlinear-v1\n")
        self.record.write_bytes(b"unknown\ngithub-v1\r")
        self.check(True)

    def test_missing_linked_or_writable_records_grant_nothing(self):
        self.check()
        self.record.symlink_to(self.ignore)
        self.check()
        self.record.unlink()
        self.record.write_text("github-v1\n")
        self.record.chmod(0o620)
        self.check()

    def test_visible_or_indexed_records_grant_nothing(self):
        self.record.write_text("github-v1\n")
        self.record.chmod(0o600)
        self.ignore.write_text("!/AUTHORIZATION.local.md\n!/authorization.local.md\n")
        self.check()
        alias = self.root / self.record.name.lower()
        alias.touch()
        subprocess.run(["git", "add", "--", alias.name], cwd=self.root, check=True)
        self.ignore.write_text("/AUTHORIZATION.local.md\n")
        self.check()

    def test_world_writable_directory_and_invalid_checkout_root_grant_nothing(self):
        self.record.write_text("github-v1\n")
        self.record.chmod(0o602)
        self.check()

        self.record.unlink()
        self.record.mkdir(mode=0o700)
        self.check()
        self.record.rmdir()

        self.record.write_text("github-v1\n")
        self.record.chmod(0o600)
        other = self.root / "real-system.md"
        other.touch()
        (self.root / "SYSTEM.md").unlink()
        (self.root / "SYSTEM.md").symlink_to(other)
        self.check()

        # Running check-grants inside a subdirectory checkout (non-empty --show-prefix) must fail.
        nested = self.root / "sub"
        (nested / "scripts").mkdir(parents=True)
        (nested / "SYSTEM.md").touch()
        (nested / "AUTHORIZATION.local.md").write_text("github-v1\n")
        (nested / "AUTHORIZATION.local.md").chmod(0o600)
        nested_checker = nested / "scripts/check-grants"
        shutil.copy(ROOT / "scripts/check-grants", nested_checker)
        result = subprocess.run([sys.executable, nested_checker], capture_output=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")

    def test_platform_and_darwin_acl_guards(self):
        from unittest.mock import patch
        self.record.write_text("github-v1\n")
        self.record.chmod(0o600)
        mod = runpy.run_path(str(self.checker))
        read_grants = mod["read_grants"]

        with patch.object(sys, "platform", "win32"):
            with self.assertRaisesRegex(ValueError, "ownership and ACL"):
                read_grants()

        real_check_output = subprocess.check_output

        def fake_check_output(cmd, *args, **kwargs):
            if cmd[0] == "/bin/ls":
                return b"-rw-------+ 1 user staff 10 Jan 1 00:00 AUTHORIZATION.local.md\n"
            return real_check_output(cmd, *args, **kwargs)

        with patch.object(sys, "platform", "darwin"), \
                patch.object(subprocess, "check_output", side_effect=fake_check_output):
            with self.assertRaisesRegex(ValueError, "ACL"):
                read_grants()

        def clean_check_output(cmd, *args, **kwargs):
            if cmd[0] == "/bin/ls":
                return b"-rw------- 1 user staff 10 Jan 1 00:00 AUTHORIZATION.local.md\n"
            return real_check_output(cmd, *args, **kwargs)

        with patch.object(sys, "platform", "darwin"), \
                patch.object(subprocess, "check_output", side_effect=clean_check_output):
            self.assertEqual(read_grants(), {b"github-v1"})
