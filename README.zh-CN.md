<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
  <img alt="Themis — 跨运行时、按需加载的全局 Agent 规则体系" src="docs/assets/banner-light.svg" width="100%">
</picture>

<h1>Themis</h1>

<p><a href="README.md">English</a> · 简体中文</p>

<p>
  <strong>一套可跨运行时复用的全局 Agent 规则体系</strong> — 统一工作方式、实跑验证、授权边界与工程交付。
</p>

<p>
  共享规则正文使用英文并按实际指令层级加载；模型与推理强度按任务和当前运行时能力选择，最高为 <code>high</code> 或其等效档位（见 <a href="SYSTEM.md#model-use-and-delegation">模型与委派规则</a>）。
</p>

<p>
  <strong><a href="#快速接入">快速接入</a></strong> ·
  <a href="https://davidhlp.github.io/Sites-Themis/zh/">官网</a> ·
  <a href="#规则地图">规则地图</a> ·
  <a href="#可选启用常驻授权">常驻授权</a> ·
  <a href="#更新与迁移">更新与迁移</a> ·
  <a href="CONTRIBUTING.md">参与贡献</a>
</p>

</div>

---

## 为什么用 Themis

随着编码 Agent 覆盖 Codex、Claude Code、Antigravity、Gemini CLI 与 T3 Code 等多套客户端，把所有提示词堆进单一全局文件既浪费上下文，又容易造成跨端规范漂移与权限失控。Themis 用最小常驻入口和清晰边界解决这些问题：

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>按需分层加载</strong><br>
      每个会话仅加载单一入口 <a href="SYSTEM.md"><code>SYSTEM.md</code></a>，其余 13 份专项规范只在触发条件成立时读取，避免无关规则持续占用上下文窗口。
    </td>
    <td width="50%" valign="top">
      <strong>跨运行时一份真源</strong><br>
      同一份本地检出同时服务多个 CLI、IDE 与远程前端；更新规范只需一次 <code>git pull --ff-only</code>，无需在各客户端和业务仓库之间来回复制。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>默认最小权限与显式边界</strong><br>
      常驻授权默认关闭，可通过 Git 忽略的本机文件按服务开启，始终受当前任务范围、运行时审批和服务权限约束。删除仓库和丢弃用户本地改动仍需明确授权。
    </td>
    <td width="50%" valign="top">
      <strong>证据驱动的工程交付</strong><br>
      从实跑验证、代码审查评分到 <code>Signed-off-by</code> 提交签署、PR 合并门禁与 Linux 受控重型任务调度，所有结论均以可复现证据为准。
    </td>
  </tr>
</table>

---

## 快速接入

每个 profile 只加载一次本检出中的共享规则；不同 profile 可以复用同一个用户级入口。

### 1. 克隆仓库

Themis 默认克隆到用户主目录下的 `.themis`。在 Linux / macOS 上，可先将 `THEMIS_ROOT` 设置为你控制且长期可访问的绝对路径。路径含空格时，请加引号，例如 `export THEMIS_ROOT="$HOME/Shared Rules/Themis"`。

**Linux / macOS**

```sh
(
  clone_dir="${THEMIS_ROOT:-$HOME/.themis}"
  case "$clone_dir" in
    /*) git clone https://github.com/DavidHLP/Themis.git "$clone_dir" ;;
    *) printf '%s\n' 'THEMIS_ROOT 必须是绝对路径。' >&2; exit 1 ;;
  esac
)
```

<details>
<summary>Windows（PowerShell / CMD）克隆命令</summary>

**Windows PowerShell**

```powershell
git clone https://github.com/DavidHLP/Themis.git (Join-Path $HOME '.themis')
```

**Windows CMD**

```bat
git clone https://github.com/DavidHLP/Themis.git "%USERPROFILE%\.themis"
```

如需自定义位置，可将任一命令的目标目录替换为带引号的绝对路径。

</details>

### 2. 配置客户端用户级入口

定位当前客户端与实际 profile 加载的用户级入口（具体位置以客户端版本和 profile 配置为准）：

| 客户端 / 前端 | 常见用户级入口位置 |
| --- | --- |
| **Codex** | `$CODEX_HOME/AGENTS.md`（未设置 `CODEX_HOME` 时通常为 `~/.codex/AGENTS.md`，Windows 为 `%USERPROFILE%\.codex\AGENTS.md`） |
| **Claude Code** | 通常为 `~/.claude/CLAUDE.md`（Windows 为 `%USERPROFILE%\.claude\CLAUDE.md`） |
| **Antigravity / Gemini CLI** | 按当前版本与 profile 实际加载的用户级规则或 `GEMINI.md` 入口定位 |
| **dsh** | 按已安装版本的文档定位用户级入口 |
| **T3 Code** | 按其启用的底层 provider 对应的用户级入口配置；委派时参考 [rules/T3CODEAGENT.md](rules/T3CODEAGENT.md) |
| **JetBrains Air、Cindy 等前端** | 使用各自 profile 实际加载的用户级入口 |

> [!WARNING]
> **避免重复加载**：如果某个 profile 同时读取用户级 `GEMINI.md` 和自己的 `AGENTS.md`，先解析符号链接，确认哪些后端共用这些文件，再**只选一个有效入口**写入。

在选定的用户级入口中加入受管块（标记名可自定，示例使用 `themis`；若检出位置不同或所选入口不支持 `~` 展开，请把 `~/.themis` 替换为实际绝对路径，如 Linux `/home/<user>/.themis`、macOS `/Users/<user>/.themis`、Windows `C:/Users/<user>/.themis` 或客户端要求的反斜杠路径）：

```markdown
<!-- themis:start -->
## Shared global rules

Read `~/.themis/SYSTEM.md` in full before task actions unless it is already in context. Follow its conditional reading instructions and the active runtime's instruction hierarchy. Report any required file you cannot read.
<!-- themis:end -->
```

> [!TIP]
> **使用原生导入时保留根路径**：若客户端支持原生导入，可用其替换示例中的读取指令（例如 Antigravity 使用 `@[Shared global rules](~/.themis/SYSTEM.md)`，Gemini CLI 按其版本使用 `@path`；不支持 `~` 展开时写绝对路径），并另留一行普通文本 `Shared rules root: ~/.themis`（或对应绝对路径），使正文内联后仍能定位专项文件和本机授权记录。直接使用上方文字指针亦可保留路径。

**接入要点**

- **不把专项文件写进入口**：[SYSTEM.md](SYSTEM.md) 仅在触发条件成立时才读 `rules/PERFORMANCE.md`、`rules/CODING.md`、`rules/GIT.md` 等，避免每个会话都承担全量上下文成本。
- **不覆盖既有规则**：受管块用于在模板或路径变化时只替换 `start` 与 `end` 之间的内容；入口中原有的工具类规则放在受管块之外，按宿主自身加载顺序排列。
- **个人偏好放在块外**：把默认语言和本机工作习惯写在受管块之外；客户端启动默认值与可用的硬性推理限制由宿主配置，按 [模型与委派规则](SYSTEM.md#model-use-and-delegation) 设置。
- **区分规则入口与任务目录**：项目级入口只放项目自身规则。其他项目的任务从其项目目录启动，临时任务使用客户端的临时工作区。
- **不建议拆分单文件复用**：专项规则通常依赖 [SYSTEM.md](SYSTEM.md)（例如 [rules/GIT.md](rules/GIT.md) 要求先加载 `SYSTEM.md` 并受其授权与范围规则约束）。仅截取部分文件时需一并保留依赖并自行维护引用关系。

<a name="4-接入验证"></a>

### 3. 接入验证

首次接入、修改入口或宿主刷新配置后，从**另一个工作目录**启动该 profile 的新会话，执行只读检查：

1. **核对单次加载**：若宿主展示了已加载的规则/上下文来源，先据此确认共享规则正文只加载了一次（模型自报不能单独证明加载次数）。
2. **只读自检**：向新会话发起一次只读提问，确认输出与本地配置完全一致：

   ```text
   请仅做只读检查并报告：
   1. 当前生效的共享规则根目录路径；
   2. 你能否从该目录读取一个专项文件（例如 rules/GIT.md）；
   3. 当前识别到的常驻授权状态。
   ```

<a name="3-可选启用常驻授权"></a>

### 可选：启用常驻授权

默认不开启任何服务的常驻授权。未启用时，agent 仍可在当前明确请求覆盖的范围内操作（例如请求开 PR 即可推送对应分支；仅请求实现代码则不含发布、合并或仓库管理）。

如需按服务启用常驻授权，开启后 agent 可在当前任务范围内执行对应操作而无需逐项确认，但仍须遵守当前任务限制、运行时审批与服务权限。完整权威定义见 [SYSTEM.md](SYSTEM.md#scope-and-authorization)：

| 授权标识 | 关键影响摘要（完整范围以 [SYSTEM.md](SYSTEM.md#scope-and-authorization) 为准） |
| --- | --- |
| `github-v1` | 覆盖任务范围内的提交、推送、PR 审查与合并、分支/标签/发布/Actions/仓库设置与权限管理，含任务所需的直接推送、强制推送与删除分支/标签/发布。 |
| `linear-v1` | 覆盖 Linear 的创建、编辑、移动、归档、删除、批量整理、状态同步及共享与权限设置。 |
| `notion-v1` | 覆盖 Notion 的创建、编辑、移动、归档、删除、批量整理、状态同步及共享与权限设置。 |

> [!CAUTION]
> 即使启用了 `github-v1`，**删除仓库**与**丢弃用户本地改动**（如 `git reset --hard`、`git clean`）始终需要单独明确授权。项目级指针不能授予常驻授权。

**开启、校验与撤销步骤**

1. 将 `THEMIS_ROOT` 显式设为**有效用户级入口所指向的 `SYSTEM.md` 所在检出目录的绝对路径**，即使用默认目录也要设置。使用默认路径时，Linux / macOS 可运行 `export THEMIS_ROOT="$HOME/.themis"`，PowerShell 可运行 `$env:THEMIS_ROOT = Join-Path $HOME '.themis'`，CMD 可运行 `set "THEMIS_ROOT=%USERPROFILE%\.themis"`。在该目录创建 `AUTHORIZATION.local.md`，每行写一个选中的标识（如 `github-v1`）。省略该文件即保持全部关闭。
2. 确保该文件位于你控制的检出目录，且为**当前用户所有、非符号链接（含 Windows 联接点）的普通文件、对其他用户不可写**（多检出并存时，仅生效于用户级入口选中的那份 `SYSTEM.md` 同目录，或你显式指定的可信来源）。
3. 在 Linux / macOS 上运行以下校验。索引检查忽略文件名大小写，以涵盖大小写不敏感的文件系统。子 shell 中任何一步失败都应先排查，校验通过后才依赖该授权。macOS 命令还会移除授权文件的访问控制列表（ACL）。Windows 可通过文件「属性 → 安全」或 `icacls` 限制写权限，并在实际检出目录核验 Git 忽略和索引状态。

   ```sh
   (
     unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE \
       GIT_LITERAL_PATHSPECS GIT_GLOB_PATHSPECS GIT_NOGLOB_PATHSPECS GIT_ICASE_PATHSPECS || exit 1
     case "${THEMIS_ROOT:-}" in
       /*) cd "$THEMIS_ROOT" || exit 1 ;;
       *) printf '%s\n' '请将 THEMIS_ROOT 设为实际检出目录的绝对路径。' >&2; exit 1 ;;
     esac
     git_prefix=$(git rev-parse --show-prefix) || exit 1
     if [ -n "$git_prefix" ] || [ -L SYSTEM.md ] || [ ! -f SYSTEM.md ]; then
       printf '%s\n' '检出根目录必须包含非符号链接的普通文件 SYSTEM.md。' >&2
       exit 1
     fi

     authorization=AUTHORIZATION.local.md
     if [ -L "$authorization" ] || [ ! -f "$authorization" ] || [ ! -O "$authorization" ]; then
       printf '%s\n' '授权文件必须是当前用户所有、非符号链接的普通文件。' >&2
       exit 1
     fi
     if ! git check-ignore --quiet --no-index -- "$authorization"; then
       printf '%s\n' '无法确认 Git 已忽略授权文件。' >&2
       exit 1
     fi
     indexed=$(git ls-files -- ":(icase)$authorization") || exit 1
     if [ -n "$indexed" ]; then
       printf '%s\n' '授权文件已出现在 Git 索引中。' >&2
       exit 1
     fi

     platform=$(uname -s) || exit 1
     case "$platform" in
       Darwin|Linux) ;;
       *) printf '%s\n' '此校验命令适用于 Linux 和 macOS。' >&2; exit 1 ;;
     esac
     chmod 600 "$authorization" || exit 1
     if [ "$platform" = Darwin ]; then
       chmod -N "$authorization" || exit 1
     fi
     printf '%s\n' '授权文件校验通过。'
   )
   ```

4. 取消授权时删除对应行或删除该文件，并在新会话中复核。

---

## 加载架构

```mermaid
flowchart TB
    Entry["客户端用户级入口<br/>AGENTS.md · CLAUDE.md · GEMINI.md"]
    Core["SYSTEM.md<br/>核心入口（每会话单次加载）"]
    Auth["AUTHORIZATION.local.md<br/>本机常驻授权（Git 忽略 · 默认关闭）"]

    subgraph OnDemand["按条件按需读取的专项规范（rules/）"]
        direction LR
        Eng["工程、界面与 AWS<br/>CODING · GIT<br/>PERFORMANCE · DESIGN · AWS"]
        Collab["协作与委派<br/>WORK · SUBAGENT · T3CODEAGENT<br/>CONTEXTBRIDGE 由 SUBAGENT 引入"]
        Spec["判断与工具<br/>PRINCIPLES · MODELSPEC<br/>CUSTOMER · TOOLS"]
    end

    Entry -->|"单一受管块 / 原生导入"| Core
    Core -.->|"核验用户级入口所选 SYSTEM.md 的同目录记录"| Auth
    Core -->|"触发条件成立时按需读取"| OnDemand
```

项目级入口的规则适用于当前仓库，不能指定可信的授权记录或授予常驻授权。本仓库的项目规则统一写在 [AGENTS.md](AGENTS.md)，由 [CLAUDE.md](CLAUDE.md) 和 [GEMINI.md](GEMINI.md) 导入。

---

## 规则地图

先读 [SYSTEM.md](SYSTEM.md)（已在上下文则复用），再按其中的触发条件选读专项文件或小节。专项文件被直接点名时也从这里进入。普通 Markdown 指针可用常规文件读取。

### 核心入口

| 文件 | 触发方式 | 职责 |
| --- | --- | --- |
| [SYSTEM.md](SYSTEM.md) | 用户级入口直接加载 | 沟通、范围与授权、数据保护、证据与汇报、署名、按需加载路由 |

### 工程、交付与界面

| 文件 | 触发方式 | 职责 |
| --- | --- | --- |
| [rules/CODING.md](rules/CODING.md) | `SYSTEM.md` 按条件加载 | 编码、实跑验证、代码审查与评分 |
| [rules/GIT.md](rules/GIT.md) | `SYSTEM.md` 按条件加载 | Git/GitHub 交付、`Signed-off-by`、PR 与合并门禁 |
| [rules/PERFORMANCE.md](rules/PERFORMANCE.md) | `SYSTEM.md` 按条件加载 | 重型任务的资源预算、热保护及退出条件 |
| [rules/DESIGN.md](rules/DESIGN.md) | `SYSTEM.md` 按条件加载 | 前端视觉、企业数据界面、聊天交互与聊天后端实施简报 |

### 持续任务、协作与委派

| 文件 | 触发方式 | 职责 |
| --- | --- | --- |
| [rules/WORK.md](rules/WORK.md) | `SYSTEM.md` 按条件加载 | 复杂与持续任务的验收、恢复、反馈、等待与阻塞 |
| [rules/SUBAGENT_INSTRUCTIONS.md](rules/SUBAGENT_INSTRUCTIONS.md) | `SYSTEM.md` 按条件加载 | 子 agent 模型与参数选择、成本、路由、任务简报、执行校验 |
| [rules/T3CODEAGENT.md](rules/T3CODEAGENT.md) | `SYSTEM.md` 按条件加载 | T3 Code 委派接口、任务交接与验收职责 |
| [rules/CONTEXTBRIDGE.md](rules/CONTEXTBRIDGE.md) | [rules/SUBAGENT_INSTRUCTIONS.md](rules/SUBAGENT_INSTRUCTIONS.md) 按需引入 | 多位参与者共享任务决策、提问与答复 |

### 判断、工具与专项场景

| 文件 | 触发方式 | 职责 |
| --- | --- | --- |
| [rules/PRINCIPLES.md](rules/PRINCIPLES.md) | `SYSTEM.md` 按条件加载 | 专项判断原则 |
| [rules/MODELSPEC.md](rules/MODELSPEC.md) | `SYSTEM.md` 按条件加载 | 阻塞事实查证、验收缺口汇报、主指标选优、交接产物核验 |
| [rules/CUSTOMER.md](rules/CUSTOMER.md) | `SYSTEM.md` 按条件加载 | 客户项目的画像查找、维护与任务验收 |
| [rules/TOOLS.md](rules/TOOLS.md) | `SYSTEM.md` 按条件加载 | 浏览器控制、codebase-memory、Graphify、执行环境、RTK、Hindsight |
| [rules/AWS.md](rules/AWS.md) | `SYSTEM.md` 在 AWS 任务中按条件加载 | AWS 技能检索，以及仅适用于 AWS 新体验的区域、服务限制与帮助等级 |

### 仓库内其余受跟踪文件

- **仓库级协作与项目说明**：[AGENTS.md](AGENTS.md) 及 `docs/agents/`（[domain.md](docs/agents/domain.md)、[issue-tracker.md](docs/agents/issue-tracker.md)、[triage-labels.md](docs/agents/triage-labels.md)）。
- **贡献指南**：[CONTRIBUTING.md](CONTRIBUTING.md) 说明变更范围、验证、提交签署和 PR 审查要求。
- **受控重型任务启动器与回归测试**：[scripts/run-lim](scripts/run-lim) 与 [tests/test_run_lim.py](tests/test_run_lim.py)。启动器仅支持 Linux，沿用 `myworkflow-heavy.scope` 和 `/var/tmp/myworkflow-heavy`，供升级前后的版本共享任务锁和热冷却状态。运行前提与资源约束见 [rules/PERFORMANCE.md](rules/PERFORMANCE.md#launch-a-cpu-only-job)。
- **文档视觉资源**：`docs/assets/`（[banner-dark.svg](docs/assets/banner-dark.svg)、[banner-light.svg](docs/assets/banner-light.svg)）提供深浅双主题 README 横幅。

---

## 更新与迁移

- **常规更新**：将 `THEMIS_ROOT` 显式设为实际检出目录的绝对路径，即使用默认目录也要设置。运行以下 Linux / macOS 命令，或在 Windows 的实际检出目录运行 `git pull --ff-only`。分支历史分叉时，命令会停止并保留现有历史。只要检出路径、导入方式和受管块模板未变，**无需修改客户端入口**；不要把规则正文复制到入口或业务仓库。

  ```sh
  (
    unset GIT_DIR GIT_WORK_TREE GIT_COMMON_DIR GIT_INDEX_FILE || exit 1
    case "${THEMIS_ROOT:-}" in
      /*) cd "$THEMIS_ROOT" || exit 1 ;;
      *) printf '%s\n' '请将 THEMIS_ROOT 设为实际检出目录的绝对路径。' >&2; exit 1 ;;
    esac
    git_prefix=$(git rev-parse --show-prefix) || exit 1
    if [ -n "$git_prefix" ] || [ ! -f SYSTEM.md ]; then
      printf '%s\n' '请选择包含 SYSTEM.md 的 Themis 检出根目录。' >&2
      exit 1
    fi
    git pull --ff-only
  )
  ```

- **需要同步入口的情况**：仅当更换检出目录、切换文字指针/原生导入方式、或更新受管块模板时，手动替换各客户端入口中 `<!-- themis:start -->` 与 `<!-- themis:end -->` 之间的内容（历史入口若使用旧标记名如 `myworkflow`，可按原标记替换或一并切换为 `themis`）。本次将专项规则收拢到 `rules/` 后，指向根目录 `SYSTEM.md` 的用户级入口无需修改，直接 `git pull --ff-only` 即可；若业务文档或自定义引用直接链接旧路径，请从 `<FILE>.md` 迁移至 `rules/<FILE>.md`（其中 `Design.md` -> `rules/DESIGN.md`、`T3CodeAgent.md` -> `rules/T3CODEAGENT.md`）。

<details>
<summary>从旧版入口 / 重复导入迁移（4 步指南）</summary>

适用于旧入口曾直接复制规则正文、存在多处重复导入，或准备迁移检出目录的情况：

1. **备份并排查入口**：先备份待修改的用户级入口文件，并核对当前 profile 实际读取的所有入口及符号链接，避免同时从多处加载。
2. **收拢为单一受管块**：移除入口中复制的规则正文与重复引用，改为单一受管块指针或原生导入。原生导入时保留 `Shared rules root:` 路径行，指向实际检出目录。
3. **迁移并复核本机授权**：若更换了检出目录，将 `AUTHORIZATION.local.md` 迁移到新 `SYSTEM.md` 同目录，将 `THEMIS_ROOT` 更新为实际检出路径，再按 [常驻授权](#可选启用常驻授权) 的步骤复核。清理或停用旧路径的入口指向，避免授权与规则错配。
4. **跨目录验证**：按 [3. 接入验证](#3-接入验证) 在另一个工作目录开启新会话确认生效；若出现规则缺失或重复加载，先恢复备份入口再排查实际加载链。

</details>

---

## 版本管理

本目录由 Git 独立管理。远端、可见性和默认分支以当前检出的实际配置为准，可用 `git remote -v` 和 `git remote show <远端名>` 核对；后续变更按 [rules/GIT.md](rules/GIT.md) 交付。

> [!IMPORTANT]
> **[.gitignore](.gitignore) 采用默认全屏蔽、白名单放行（inverse selection）策略**：仅明确列出的受跟踪路径会进入 Git，本机授权记录 `AUTHORIZATION.local.md`、凭据、会话记录与本地缓存默认均被排除。新增需纳入版本管理的文件时，须显式加入 `.gitignore` 白名单；提交前仍需检查实际改动内容。

---

## 外部工具推荐

以下工具均为按需选装，本仓库不依赖其中任何一个。标有 [rules/TOOLS.md](rules/TOOLS.md) 链接的工具在本仓库中有配套使用规范，其余仅作互补参考。

| 工具 | 定位与用途 | 配套规范 |
| --- | --- | --- |
| [RTK](https://github.com/rtk-ai/rtk) | 过滤常见开发命令的输出，减少 agent 读取输出时消耗的 token。 | [rules/TOOLS.md#rtk](rules/TOOLS.md#rtk) |
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | 在本地持久化代码、文档和基础设施的关系图，支持通过 MCP 查询和按变更选择测试。 | [rules/TOOLS.md](rules/TOOLS.md#structural-code-exploration-and-graphify) |
| [Graphify](https://github.com/Graphify-Labs/graphify) | 将代码、文档、SQL 模式、配置和 PDF 整理成可查询的知识图谱。 | [rules/TOOLS.md](rules/TOOLS.md#structural-code-exploration-and-graphify) |
| [Hindsight](https://github.com/vectorize-io/hindsight) | 让 agent 从过往任务中积累经验，供后续任务复用。 | [rules/TOOLS.md](rules/TOOLS.md#shared-hindsight-standard) |
| [T3 Code](https://github.com/pingdotgg/t3code) | 从任意电脑或手机远程访问和控制 Codex、Claude Code 等编码 agent。 | 互补参考 |
| [context-mode](https://github.com/mksglu/context-mode) | 将大量工具输出保留在本地，供 agent 按需检索，节省上下文空间。 | 互补参考 |
| [Caveman](https://github.com/JuliusBrussee/caveman) | 缩短 agent 的回复并压缩工具输出，原始输出可恢复。 | 互补参考 |
| [mattpocock/skills](https://github.com/mattpocock/skills) | 为代码审查、调试和测试驱动开发等工程任务提供可复用的 agent 技能。 | 互补参考 |
| [Ponytail](https://github.com/DietrichGebert/ponytail) | 引导 agent 用足以解决问题的最小改动完成任务，减少过度设计。 | 互补参考 |

---

## 参与贡献

欢迎改进共享规则、接入文档与 Linux 受控任务启动器。提交变更前请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [rules/GIT.md](rules/GIT.md)，确保范围聚焦、链接有效且包含人类签署者的 `Signed-off-by`。

Themis 采用 [MIT 许可证](LICENSE)。
