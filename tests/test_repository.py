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

    def test_standing_grant_names(self):
        grants = runpy.run_path(str(ROOT / "scripts/check-grants"))["GRANTS"]
        names = re.findall(r"`([\w-]+-v\d+)`", (ROOT / "SYSTEM.md").read_text())
        self.assertCountEqual(names, (grant.decode() for grant in grants))

    def test_public_files(self):
        files = b"".join(os.fsencode(p) + b"\0" for p in public_files())
        ignored = subprocess.run(["git", "check-ignore", "--no-index", "-z", "--stdin"],
                                 cwd=ROOT, input=files, stdout=subprocess.PIPE)
        self.assertEqual(ignored.returncode, 1, ignored.stdout)
        for name in ("AUTHORIZATION.local.md", ".env", "rules/private.md", "tests/private.py",
                     "skills/themis-private/SKILL.md", "skills/themis-arena/notes.md"):
            subprocess.run(["git", "check-ignore", "--quiet", "--no-index", name], cwd=ROOT, check=True)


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
