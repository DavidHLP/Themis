<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
  <img alt="Themis" src="docs/assets/banner-light.svg" width="100%">
</picture>

# Themis

[简体中文](README.zh-CN.md) · [Website](https://davidhlp.github.io/Sites-Themis/) · [MIT license](LICENSE)

Use one trusted checkout for coding agents across projects. [SYSTEM.md](SYSTEM.md) routes each task to its rules, including [how to choose a subagent and model](rules/SUBAGENTS.md).

[Themis evaluation guide](docs/evaluation/README.md) · [Model behavior and data](docs/evaluation/profiles.md) · [Public benchmarks](docs/evaluation/profiles.md#公开榜单) · [Experiment design](docs/evaluation/methods.md)

## Quick start

Clone to a directory you control. This example uses a Unix shell.

```sh
git clone https://github.com/DavidHLP/Themis.git "$HOME/.themis"
```

In PowerShell use `git clone https://github.com/DavidHLP/Themis.git (Join-Path $HOME '.themis')`.

Add the following block to **one effective user-level entry** per profile. Typical entries include `$CODEX_HOME/AGENTS.md` (default `~/.codex/AGENTS.md`), `~/.claude/CLAUDE.md` and the active Gemini profile's `GEMINI.md`. In T3 Code use the underlying provider's entry. Check symlinks and shared profiles first.

```markdown
<!-- themis:start -->
## Shared global rules

Read `~/.themis/SYSTEM.md` once before acting. Follow its conditional links within the host's instruction hierarchy. Report any required file you cannot read.
<!-- themis:end -->
```

Use the checkout's absolute path for custom locations or clients without tilde expansion. With a native import, retain the checkout path alongside it so relative rules can be located. Put shared personal rules in `USER.local.md` (see [Optional personal rules](#personal-rules)) and client-specific settings outside the block.

### Verify the setup

Start a fresh session outside this repository. Check the host's loaded sources for duplicate imports. Ask the client to report its shared root, whether it can read [the Git rules](rules/GIT.md), whether it loaded `USER.local.md` (if created) and which standing grants it recognizes, without making changes. Compare with your configuration.

<a name="personal-rules"></a>

## Optional personal rules

To share personal user-level rules across all projects and clients without duplicating them in every client entry, create `USER.local.md` beside `SYSTEM.md` in the trusted checkout. Never commit it; `.gitignore` ignores it by default.

Use `USER.local.md` for personal preferences, workflow conventions, optional feature toggles (such as second opinions) or conditional pointers to other local untracked files under `rules/` (for example `rules/*.local.md`). Keep it an untracked regular file you own with owner-only write permissions (for example `chmod 600 USER.local.md`), free of symlinks. On Linux or macOS, you can verify `USER.local.md` and `rules/*.local.md` without granting any permissions via `python3 scripts/check-grants --check-local-files`.

`USER.local.md` is read only from the trusted checkout, never from a project repository, and is skipped silently when absent. It confers no standing grants (use [Optional standing authorization](#standing-authorization) instead) and cannot weaken core safeguards in `SYSTEM.md`. Keep client-specific settings outside the shared block in that client's entry file.

## Optional second opinions

[Second opinions](rules/TOOLS.md#optional-second-opinions) are off by default. To enable them, replace the placeholders below in `USER.local.md` (shared across clients) or in your personal instructions outside the shared block. The explicit rule reference covers design discussions even when no tools would otherwise be needed. Enable automatic resumption only if your channel supports it.

```text
For <tasks and environment>, read ~/.themis/rules/TOOLS.md (Optional second opinions).
Consult <reviewer> only when <availability check> passes and sharing is authorized.
If work can continue, send one question via <notification method> and keep working.
If blocked, end with the question only when <completion event> notifies the reviewer
and <reply mechanism> resumes the task. Otherwise continue independently or report the blocker.
```

## Optional skills

Choose the workflows you need. Keep the shared entry above unchanged. A skill adds no permissions and never requires running the others.

| Skill | When to use it |
|---|---|
| [themis-verify-project](skills/themis-verify-project/SKILL.md) | Exercise a real user path or capture a repeatable acceptance procedure in the target project. |
| [themis-issue-investigate](skills/themis-issue-investigate/SKILL.md) | Find unclaimed work, reproduce a report or isolate its cause. |
| [themis-pr-lifecycle](skills/themis-pr-lifecycle/SKILL.md) | Check a PR, watch CI, handle feedback or deliver to the requested endpoint. |
| [themis-interrogate](skills/themis-interrogate/SKILL.md) | Review a single diff, PR or design proposal for regressions and counterexamples. |
| [themis-resume-work](skills/themis-resume-work/SKILL.md) | Reconcile a handoff with current artifacts before reporting or continuing. |
| [themis-reflect](skills/themis-reflect/SKILL.md) | Turn recurring corrections into recommendations without repeating private details. |
| [themis-arena](skills/themis-arena/SKILL.md) | Compare candidates under one trial budget. Run each deterministic case once per implementation by default. |
| [codebase-memory](skills/codebase-memory/SKILL.md) | Trace callers and check graph coverage with the codebase-memory MCP server. |
| [diagnose-command-pipeline](skills/diagnose-command-pipeline/SKILL.md) | Isolate shell quoting, input and parsing failures without repeating writes. |
| [recover-tool-call](skills/recover-tool-call/SKILL.md) | Reconcile an uncertain API result before retrying. |
| [webapp-testing](skills/webapp-testing/SKILL.md) | Check local web interactions and layout with Python Playwright. |

The webapp-testing instructions adapt the Anthropic skill. Its server helper and [Apache 2.0 license](skills/webapp-testing/LICENSE.txt) are included.

If your client shows only skill names, ask for a review explicitly, e.g. `$themis-interrogate Review this PR diff for regressions.` If `codex features list` includes `omit_skill_descriptions`, you can start one session with `codex -c features.omit_skill_descriptions=false` to include descriptions in the model's context.

Link each selected folder from the trusted checkout into the client's skill directory. Codex and Gemini CLI can share `~/.agents/skills`. For Claude Code use `~/.claude/skills`. In T3 Code choose the underlying provider's directory. This Unix example leaves existing entries untouched.

```sh
skill=themis-verify-project
dest="$HOME/.agents/skills"
src="$HOME/.themis/skills/$skill"
test -f "$src/SKILL.md" && mkdir -p "$dest" && ln -s "$src" "$dest/"
```

In a fresh session outside Themis, check that each selected name appears once. To remove a skill, verify the link target with `readlink "$dest/$skill"` and unlink only the matching link. Keep the source folder.

<a name="standing-authorization"></a>

## Optional standing authorization

Grants default to off. Read the [scope and consequences](SYSTEM.md#scope-and-authorization) before opting in. In the trusted checkout only, create `AUTHORIZATION.local.md` beside `SYSTEM.md` with one selected identifier per line. Never commit it.

On Linux or macOS with Git and Python 3.9+, run the [checker](scripts/check-grants) from that checkout. Use only the identifiers printed on success. If permissions are unsafe, review the file and restrict writes to its owner first. On macOS also check extended ACLs.

```sh
python3 scripts/check-grants
```

On other platforms or without the checker, verify the record is a regular file you own, free of symlinks and reparse points, with no write access for others. Run all Git checks from the trusted checkout root in a clean process with all `GIT_*` variables unset, including repository, index and pathspec overrides. Require `git rev-parse --show-prefix` to succeed with an empty prefix. Confirm `git check-ignore --no-index -- AUTHORIZATION.local.md` succeeds and `git ls-files -- ":(icase)AUTHORIZATION.local.md"` succeeds with no matches. Only exact identifier lines count. Any uncertainty disables standing grants. Remove the line or file to revoke and verify in a new session.

## Updates and migration

Back up your entry before moving it. Run `git pull --ff-only` in the trusted checkout. Existing pointers to `SYSTEM.md` still work. Replace direct imports of retired guides with this entry. For older `myworkflow` setups, keep the existing markers and replace only their contents. Remove duplicate imports. If the checkout moved, relocate `USER.local.md` (and any local rule files) as well as any opted-in authorization record, recheck grants and [verify the setup](#verify-the-setup). Restore the backup if loading fails.

Optional read-only helpers for external repositories and subagent selection: [check-commit-policy](scripts/check-commit-policy) (validates `rules/GIT.md` authorship, sign-off and AI-disclosure placement without installing hooks) and [check-subagent-model](scripts/check-subagent-model) (filters banned models/aliases and verifies returned provider, model and format against `rules/SUBAGENTS.md`).

For changes here, run `python3 -B -m unittest discover -s tests` on Linux. Live workload controls require a [compatible host](rules/PERFORMANCE.md#launch-a-cpu-only-job).
