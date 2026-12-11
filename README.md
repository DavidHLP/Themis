<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
  <img alt="Themis — Global Agent Rulebook" src="docs/assets/banner-light.svg" width="100%">
</picture>

<h1>Themis</h1>

<p>English · <a href="README.zh-CN.md" lang="zh-CN">简体中文</a></p>

<p>
  <strong>One global rulebook for coding agents across runtimes</strong> — shared practices for verification, authorization, and delivery.
</p>

<p>
  Shared instructions follow the host's instruction hierarchy. Choose the lowest reasoning effort that fits the task, up to <code>high</code> or its documented equivalent. <a href="SYSTEM.md#model-use-and-delegation">Model use and delegation</a>
</p>

<p>
  <strong><a href="#quick-start">Quick start</a></strong> ·
  <a href="https://davidhlp.github.io/Sites-Themis/">Website</a> ·
  <a href="#rule-map">Rule map</a> ·
  <a href="#standing-authorization">Standing authorization</a> ·
  <a href="#updates-and-migration">Updates and migration</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

</div>

---

<a name="为什么用-themis"></a>
<a name="how-themis-works"></a>

## Why Themis

Themis gives Codex, Claude Code, Gemini CLI, T3 Code, and other clients one place to load the global rules they need for each task.

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>Rules loaded on demand</strong><br>
      Load <a href="SYSTEM.md"><code>SYSTEM.md</code></a> once per session. Its conditions tell the agent which additional guidance to read for the task.
    </td>
    <td width="50%" valign="top">
      <strong>One checkout across runtimes</strong><br>
      Point CLI, IDE, and remote clients at the same checkout. A single <code>git pull --ff-only</code> updates the rules for every linked profile.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>Explicit authorization</strong><br>
      Standing authorization is off by default. Enable it per service in a local file ignored by Git. Grants remain subject to task scope, host approvals, and service permissions.
    </td>
    <td width="50%" valign="top">
      <strong>Verification and delivery</strong><br>
      Shared guidance covers running checks, reviewing code, signing off commits, applying pull request merge gates, and running heavy jobs on Linux.
    </td>
  </tr>
</table>

---

<a name="快速接入"></a>

## Quick start

Load the shared rules once per profile. Multiple profiles can use the same user-level entry.

<a name="1-克隆仓库"></a>

### 1. Clone the repository

The default checkout is `~/.themis`. On Linux and macOS, set `THEMIS_ROOT` to a different absolute path before cloning if needed. Quote paths that contain spaces.

**Linux / macOS**

```sh
(
  clone_dir="${THEMIS_ROOT:-$HOME/.themis}"
  case "$clone_dir" in
    /*) git clone https://github.com/DavidHLP/Themis.git "$clone_dir" ;;
    *) printf '%s\n' 'THEMIS_ROOT must be an absolute path.' >&2; exit 1 ;;
  esac
)
```

<details>
<summary>Windows clone commands</summary>

**Windows PowerShell**

```powershell
git clone https://github.com/DavidHLP/Themis.git (Join-Path $HOME '.themis')
```

**Windows Command Prompt**

```bat
git clone https://github.com/DavidHLP/Themis.git "%USERPROFILE%\.themis"
```

To use a custom location, replace the destination with a quoted absolute path.

</details>

<a name="2-配置客户端用户级入口"></a>

### 2. Configure the user-level entry file

Use the file actually loaded by your client version and profile.

| Client | Typical user-level entry |
| --- | --- |
| **Codex** | `$CODEX_HOME/AGENTS.md` or, by default, `~/.codex/AGENTS.md` on Linux and macOS and `%USERPROFILE%\.codex\AGENTS.md` on Windows. |
| **Claude Code** | Typically `~/.claude/CLAUDE.md` on Linux and macOS and `%USERPROFILE%\.claude\CLAUDE.md` on Windows. |
| **Antigravity / Gemini CLI** | The user-level rule file or `GEMINI.md` loaded by the active profile. |
| **dsh** | The user-level entry documented for the installed version. |
| **T3 Code** | The user-level entry for the underlying provider. See [rules/T3CODEAGENT.md](rules/T3CODEAGENT.md) for delegation. |
| **JetBrains Air, Cindy, and other clients** | The user-level entry loaded by the active profile. |

> [!WARNING]
> **Avoid duplicate imports.** If a profile reads both `GEMINI.md` and `AGENTS.md`, resolve symlinks and check which profiles share those files. Add the block to **one effective entry** per profile.

Add this managed block to the selected entry. Replace `~/.themis` with the actual absolute checkout path if it differs or the client cannot expand `~`.

```markdown
<!-- themis:start -->
## Shared global rules

Read `~/.themis/SYSTEM.md` in full before task actions unless it is already in context. Follow its conditional reading instructions and the active runtime's instruction hierarchy. Report any required file you cannot read.
<!-- themis:end -->
```

> [!TIP]
> **Keep the root path visible with native imports.** If your client supports native imports, you can replace the reading instruction with its import syntax. For example, Antigravity supports `@[Shared global rules](~/.themis/SYSTEM.md)`, and Gemini CLI uses `@path` where supported. Keep a separate plain-text line such as `Shared rules root: ~/.themis` in the block so the agent can find neighboring files after the host inlines `SYSTEM.md`.

**Setup notes**

- Let [SYSTEM.md](SYSTEM.md) load specialized files only as needed. Keep those files in the checkout because they depend on its shared scope and rules.
- Maintain existing instructions and personal preferences outside the managed block. Set startup defaults and enforced limits in the host configuration. [Model use and delegation](SYSTEM.md#model-use-and-delegation)
- Keep repository-specific rules in the project-level entry. Open unrelated work in its own project directory or in your client's scratch workspace.

<a name="3-接入验证"></a>
<a name="4-接入验证"></a>

### 3. Verify the setup

Open a new session with the configured profile from a different working directory.

1. **Check for one load.** If the host shows loaded instruction sources, confirm there that it loaded the shared rules once.
2. **Check the active checkout.** Ask the agent to run this read-only check and compare the answer with your local configuration.

   ```text
   Report the active shared rules root, whether you can read rules/GIT.md from it,
   and which standing authorizations you recognize. Do not change any files.
   ```

<a name="standing-authorization"></a>
<a name="可选启用常驻授权"></a>
<a name="3-可选启用常驻授权"></a>

### Optional standing authorization

Standing authorization is off by default. An explicit request can still authorize individual actions, such as pushing a branch to open a pull request. A standing grant lets the agent perform covered operations within the current task, subject to host approvals and service permissions. [Scope and authorization](SYSTEM.md#scope-and-authorization)

| Identifier | Scope |
| --- | --- |
| `github-v1` | GitHub development delivery, including commits, pushes, PR reviews and merges, issues, projects, Actions, branch, tag, and release management, and repository settings and permissions. Includes in-scope direct pushes, force pushes, and deletion of branches, tags, and releases. |
| `linear-v1` | Linear management, including creation, edits, moves, archival, deletion, bulk organization, status synchronization, sharing, and permissions. |
| `notion-v1` | Notion management, including creation, edits, moves, archival, deletion, bulk organization, status synchronization, sharing, and permissions. |

> [!CAUTION]
> Deleting a repository requires an explicit instruction naming it. Discarding local user changes also requires explicit authorization. Project-level instructions cannot grant standing authorization.

**Enable, verify, and revoke a grant**

1. Set `THEMIS_ROOT` to the absolute directory of the trusted `SYSTEM.md` selected by your user-level entry, even if you used the default location. For that default, use `export THEMIS_ROOT="$HOME/.themis"` in Linux or macOS, `$env:THEMIS_ROOT = Join-Path $HOME '.themis'` in PowerShell, or `set "THEMIS_ROOT=%USERPROFILE%\.themis"` in Command Prompt.
2. Create `AUTHORIZATION.local.md` beside that `SYSTEM.md`, with one selected identifier per line. Use a checkout you control and a regular file you own. The file must be free of symlinks and Windows reparse points, writable only by you, ignored by Git, and absent from the index.
3. On Linux and macOS, use the check below before relying on the grant. It restricts file permissions and removes any ACL on macOS. On Windows, verify ownership and restrict write access through file security settings or `icacls`, then check ignore and index status in the actual checkout.

   ```sh
   (
     unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE \
       GIT_LITERAL_PATHSPECS GIT_GLOB_PATHSPECS GIT_NOGLOB_PATHSPECS GIT_ICASE_PATHSPECS || exit 1
     case "${THEMIS_ROOT:-}" in
       /*) cd "$THEMIS_ROOT" || exit 1 ;;
       *) printf '%s\n' 'Set THEMIS_ROOT to the absolute checkout path.' >&2; exit 1 ;;
     esac
     git_prefix=$(git rev-parse --show-prefix) || exit 1
     if [ -n "$git_prefix" ] || [ -L SYSTEM.md ] || [ ! -f SYSTEM.md ]; then
       printf '%s\n' 'Choose a checkout root containing SYSTEM.md as a regular file.' >&2
       exit 1
     fi

     authorization=AUTHORIZATION.local.md
     if [ -L "$authorization" ] || [ ! -f "$authorization" ] || [ ! -O "$authorization" ]; then
       printf '%s\n' 'Use an authorization file you own that is a regular file and not a symlink.' >&2
       exit 1
     fi
     if ! git check-ignore --quiet --no-index -- "$authorization"; then
       printf '%s\n' 'Git must ignore the authorization file.' >&2
       exit 1
     fi
     indexed=$(git ls-files -- ":(icase)$authorization") || exit 1
     if [ -n "$indexed" ]; then
       printf '%s\n' 'The authorization file must be absent from the Git index.' >&2
       exit 1
     fi

     platform=$(uname -s) || exit 1
     case "$platform" in
       Darwin|Linux) ;;
       *) printf '%s\n' 'This check supports Linux and macOS.' >&2; exit 1 ;;
     esac
     chmod 600 "$authorization" || exit 1
     if [ "$platform" = Darwin ]; then
       chmod -N "$authorization" || exit 1
     fi
     printf '%s\n' 'Authorization file checks passed.'
   )
   ```

4. To revoke a grant, remove its line or delete the file, then verify the result in a new session.

---

<a name="加载架构"></a>

## Loading order

```mermaid
flowchart TB
    Entry["User-level entry<br/>AGENTS.md · CLAUDE.md · GEMINI.md"]
    Core["SYSTEM.md<br/>Loaded once per session"]
    Auth["AUTHORIZATION.local.md<br/>Optional · local · ignored by Git"]

    subgraph OnDemand["Specialized guidance loaded on demand (rules/)"]
        direction LR
        Eng["Engineering, design, and AWS<br/>CODING · GIT<br/>PERFORMANCE · DESIGN · AWS"]
        Collab["Collaboration and delegation<br/>WORK · SUBAGENT · T3CODEAGENT<br/>SUBAGENT points to CONTEXTBRIDGE"]
        Spec["Judgment and tools<br/>PRINCIPLES · MODELSPEC<br/>CUSTOMER · TOOLS"]
    end

    Entry -->|"Managed block or native import"| Core
    Core -.->|"Verified beside the trusted SYSTEM.md"| Auth
    Core -->|"Conditional reading"| OnDemand
```

Project-level instructions apply to the current repository. Themis keeps its project instructions in [AGENTS.md](AGENTS.md), which [CLAUDE.md](CLAUDE.md) and [GEMINI.md](GEMINI.md) import.

---

<a name="规则地图"></a>

## Rule map

Start with [SYSTEM.md](SYSTEM.md) and follow its conditions to the relevant files or sections. Reuse it if it is already in context.

### Core entry point

| File | When to read it | What it covers |
| --- | --- | --- |
| [SYSTEM.md](SYSTEM.md) | At session start | Communication, scope, authorization, verification, and conditional reading. |

### Engineering, delivery, and design

| File | When to read it | What it covers |
| --- | --- | --- |
| [rules/CODING.md](rules/CODING.md) | For code edits, code review, or runnable changes. Read the verification section for documentation edits. | Coding, verification, and code review. |
| [rules/GIT.md](rules/GIT.md) | Before repository edits or Git and GitHub writes. | Git delivery, commit sign-off, and pull request merge gates. |
| [rules/PERFORMANCE.md](rules/PERFORMANCE.md) | Before starting heavy work. | Resource budgets, thermal safeguards, and exit conditions. |
| [rules/DESIGN.md](rules/DESIGN.md) | For UI design, implementation, and review, including chat-specific work. | Visual direction, enterprise data interfaces, chat interactions, and chat backend guidance. |

### Ongoing work, collaboration, and delegation

| File | When to read it | What it covers |
| --- | --- | --- |
| [rules/WORK.md](rules/WORK.md) | For complex, multi-stage, resumed, or ongoing work. | Acceptance, recovery, feedback, and blockers. |
| [rules/SUBAGENT_INSTRUCTIONS.md](rules/SUBAGENT_INSTRUCTIONS.md) | Before preparing an authorized delegation. | Model selection, task briefs, and verification. |
| [rules/T3CODEAGENT.md](rules/T3CODEAGENT.md) | Before using T3 Code delegation routes. | Task routing, handoff, and delivery. |
| [rules/CONTEXTBRIDGE.md](rules/CONTEXTBRIDGE.md) | When referenced by the subagent instructions. | Shared decisions, questions, and answers across participants. |

### Judgment, tools, and specialized work

| File | When to read it | What it covers |
| --- | --- | --- |
| [rules/PRINCIPLES.md](rules/PRINCIPLES.md) | For the specific judgment calls identified in `SYSTEM.md`. | Principles for assessing evidence and making scoped decisions. |
| [rules/MODELSPEC.md](rules/MODELSPEC.md) | When `SYSTEM.md` calls for the relevant section. | Blockers, acceptance gaps, quantitative trials, and handoffs. |
| [rules/CUSTOMER.md](rules/CUSTOMER.md) | When task intake reveals a customer-project signal. | Customer profiles and project acceptance. |
| [rules/TOOLS.md](rules/TOOLS.md) | Before using the relevant tool or workflow. | Browser control, code exploration, execution environments, RTK, and Hindsight. |
| [rules/AWS.md](rules/AWS.md) | Before AWS work, as directed by `SYSTEM.md`. | AWS skill discovery and guidance scoped to the new AWS experience. |

### Other repository files

- **Repository guidance.** [AGENTS.md](AGENTS.md) and the notes on [domain terminology](docs/agents/domain.md), [issue tracking](docs/agents/issue-tracker.md), and [triage labels](docs/agents/triage-labels.md).
- **Contribution guide.** Change scope, verification, commit sign-off, and pull request review. [CONTRIBUTING.md](CONTRIBUTING.md)
- **Linux workload launcher.** Pre-upgrade and current versions share the job lock and cooldown state through `myworkflow-heavy.scope` and `/var/tmp/myworkflow-heavy`. [Launcher](scripts/run-lim) · [Regression tests](tests/test_run_lim.py) · [Prerequisites](rules/PERFORMANCE.md#launch-a-cpu-only-job)
- **README banners.** [Dark theme](docs/assets/banner-dark.svg) · [Light theme](docs/assets/banner-light.svg)

---

<a name="更新与迁移"></a>

## Updates and migration

- **Regular updates.** On Linux and macOS, set `THEMIS_ROOT` to your actual absolute checkout path, then run the command below. On Windows, run `git pull --ff-only` from the root of the actual Themis checkout. A diverged branch stops the update and preserves the existing history.

  ```sh
  (
    unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE || exit 1
    case "${THEMIS_ROOT:-}" in
      /*) cd "$THEMIS_ROOT" || exit 1 ;;
      *) printf '%s\n' 'Set THEMIS_ROOT to the absolute checkout path.' >&2; exit 1 ;;
    esac
    git_prefix=$(git rev-parse --show-prefix) || exit 1
    if [ -n "$git_prefix" ] || [ ! -f SYSTEM.md ]; then
      printf '%s\n' 'Choose the Themis checkout root containing SYSTEM.md.' >&2
      exit 1
    fi
    git pull --ff-only
  )
  ```

- **When to edit the user-level entry.** Update the managed block when you change the checkout path, import style, or block template. Replace the contents between `<!-- themis:start -->` and `<!-- themis:end -->`. Setups pointing to root `SYSTEM.md` do not need entry changes for the `rules/` directory layout update—run `git pull --ff-only`, and update any direct references from `<FILE>.md` to `rules/<FILE>.md` (with `Design.md` -> `rules/DESIGN.md` and `T3CodeAgent.md` -> `rules/T3CODEAGENT.md`).

<details>
<summary>Migrate copied rules, duplicate imports, or an old checkout</summary>

1. Back up the user-level entry files that you will edit. Identify every file and symlink the profile loads.
2. Replace copied rules and duplicate imports with one managed block per profile. Keep the root path visible with native imports. For an older block marked `myworkflow`, you can keep its markers or switch them to `themis`.
3. If you moved the checkout and use standing authorization, move the local authorization file beside the new `SYSTEM.md`. Update `THEMIS_ROOT`, repeat the [authorization checks](#standing-authorization), and remove stale pointers.
4. [Verify the setup](#3-verify-the-setup) in a fresh session from a different working directory. Restore the backed-up entry files if a load check fails, then trace which file the profile is reading.

</details>

---

<a name="版本管理"></a>

## Version control

Use `git remote -v` and `git remote show <remote>` to confirm the repository and default branch for your checkout. [Git and GitHub delivery](rules/GIT.md)

> [!IMPORTANT]
> The [Git allowlist](.gitignore) excludes new paths by default, including local authorization, credentials, session data, and caches. Add new public files to the allowlist and review the staged diff before committing.

---

<a name="外部工具推荐"></a>

## Optional tools

Install tools as needed. The links in the last column point to Themis guidance where available.

| Tool | What it adds | Themis guidance |
| --- | --- | --- |
| [RTK](https://github.com/rtk-ai/rtk) | Filters development command output to reduce context use. | [RTK](rules/TOOLS.md#rtk) |
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | Stores a queryable local graph of code, documentation, and infrastructure. | [Structural code exploration](rules/TOOLS.md#structural-code-exploration-and-graphify) |
| [Graphify](https://github.com/Graphify-Labs/graphify) | Builds queryable graphs from code, documents, schemas, and configuration. | [Graphify](rules/TOOLS.md#structural-code-exploration-and-graphify) |
| [Hindsight](https://github.com/vectorize-io/hindsight) | Memory from prior tasks that agents can retrieve in later sessions. | [Shared Hindsight standard](rules/TOOLS.md#shared-hindsight-standard) |
| [T3 Code](https://github.com/pingdotgg/t3code) | Remote access to coding agents from a computer or phone. | — |
| [context-mode](https://github.com/mksglu/context-mode) | Keeps large tool outputs available for retrieval on demand. | — |
| [Caveman](https://github.com/JuliusBrussee/caveman) | Concise agent responses and compressed tool output. | — |
| [mattpocock/skills](https://github.com/mattpocock/skills) | Reusable skills for code review, debugging, and test-driven development. | — |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | Guidance for keeping changes as small as the task allows. | — |

---

<a name="参与贡献"></a>

## Contributing

Contributions to the shared rules, setup documentation, and Linux workload launcher are welcome. Keep the diff focused, check the affected links and behavior, and include the human signer’s `Signed-off-by` trailer. [Contribution guide](CONTRIBUTING.md) · [Commit message requirements](rules/GIT.md#commit-message-requirements)

Themis is available under the [MIT License](LICENSE).
