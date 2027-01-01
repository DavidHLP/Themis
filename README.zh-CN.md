<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/banner-light.svg">
  <img alt="Themis" src="docs/assets/banner-light.svg" width="100%">
</picture>

# Themis

[English](README.md) · [官网](https://davidhlp.github.io/Sites-Themis/zh/) · [MIT 许可证](LICENSE)

多个项目的编码助手可以共用一份可信检出。[SYSTEM.md](SYSTEM.md) 按任务指向专项规则，包括[如何选择子代理和模型](rules/SUBAGENTS.md)。

[项目评测与复核](docs/evaluation/README.md) · [九款模型行为记录](docs/evaluation/profiles.md) · [公开榜单](docs/evaluation/profiles.md#公开榜单) · [实验方法](docs/evaluation/methods.md)

## 快速接入

把仓库克隆到自己控制的目录。以下命令适用于 Unix shell。

```sh
git clone https://github.com/DavidHLP/Themis.git "$HOME/.themis"
```

PowerShell 使用 `git clone https://github.com/DavidHLP/Themis.git (Join-Path $HOME '.themis')`。

每个配置只在**一个实际生效的用户级入口**中添加下方区块。常见入口有 `$CODEX_HOME/AGENTS.md`（默认 `~/.codex/AGENTS.md`）、`~/.claude/CLAUDE.md` 和当前 Gemini 配置使用的 `GEMINI.md`。T3 Code 使用底层提供方的入口。先检查符号链接及配置文件是否共用。

```markdown
<!-- themis:start -->
## Shared global rules

Read `~/.themis/SYSTEM.md` once before acting. Follow its conditional links within the host's instruction hierarchy. Report any required file you cannot read.
<!-- themis:end -->
```

自定义目录或客户端不展开波浪号时，请改用绝对路径。使用原生导入时，另留检出路径，便于定位相邻规则。跨客户端共用的个人规则可放在 `USER.local.md`（见[可选的个人本地规则](#personal-rules)），客户端独有设置放在区块外。

### 接入验证

在仓库外启动新会话。检查宿主显示的加载来源有无重复导入。让客户端在只读模式下报告共享根目录、能否读取 [Git 规则](rules/GIT.md)、是否加载了 `USER.local.md`（若已创建），以及识别出的常驻授权。与自己的配置核对。

<a name="personal-rules"></a>

## 可选的个人本地规则

如需在所有项目和客户端之间共用个人用户级规则，避免在各个客户端入口中重复维护，可在可信检出的 `SYSTEM.md` 旁创建 `USER.local.md`。不要提交此文件；`.gitignore` 默认将其忽略。

`USER.local.md` 适合存放个人偏好、工作流约定、可选功能开关（如第二意见），或指向 `rules/` 下其他未追踪本地规则文件（如 `rules/*.local.md`）的条件路由。请保持它为本人所有、仅所有者可写（例如 `chmod 600 USER.local.md`）且不含符号链接的未追踪普通文件。在 Linux 或 macOS 上，可运行 `python3 scripts/check-grants --check-local-files` 校验 `USER.local.md` 与 `rules/*.local.md`（仅做只读安全检查，不授予任何权限）。

`USER.local.md` 仅从可信检出根目录读取，不会从业务项目仓库读取；文件不存在时静默跳过。它不授予常驻权限（常驻权限仍仅由[可选启用常驻授权](#standing-authorization)控制），也不能削弱 `SYSTEM.md` 中的核心安全护栏。仅针对单个客户端的设置仍可留在对应入口的共享区块之外。

## 可选的第二意见

[第二意见](rules/TOOLS.md#optional-second-opinions)默认关闭。要启用，请在 `USER.local.md`（跨客户端共用）或共享区块外的个人指令中加入以下内容，并替换占位符。显式引用规则可以覆盖无需调用工具的纯设计讨论。只有渠道支持自动续跑时，才启用对应步骤。

```text
在<适用任务和环境>中，读取 ~/.themis/rules/TOOLS.md 的 Optional second opinions 一节。
仅在<可用性检查>通过且上下文共享已获授权时，向<评审者>咨询。
还有独立工作时，通过<通知方式>提问一次，继续工作。
必须等回复时，只有在<完成事件>能通知评审者、<回复机制>能自动续跑的情况下，
才以问题结束本轮。否则独立继续或说明卡点。
```

## 可选技能

按需选择工作流，保持上面的共享入口不变。每项技能都能独立使用，不增加任何权限。

| 技能 | 适用场景 |
|---|---|
| [themis-verify-project](skills/themis-verify-project/SKILL.md) | 通过真实用户路径验收，在目标项目中沉淀可重复执行的步骤。 |
| [themis-issue-investigate](skills/themis-issue-investigate/SKILL.md) | 筛选无人跟进的问题、复现缺陷或定位根因。 |
| [themis-pr-lifecycle](skills/themis-pr-lifecycle/SKILL.md) | 查询 PR、监控 CI、处理评审意见，按请求完成相应的交付步骤。 |
| [themis-interrogate](skills/themis-interrogate/SKILL.md) | 独立审查一份 diff、一个 PR 或一项设计方案，检查回归并验证反例。 |
| [themis-resume-work](skills/themis-resume-work/SKILL.md) | 对照当前产物核实交接记录，汇报进度或继续任务。 |
| [themis-reflect](skills/themis-reflect/SKILL.md) | 复盘反复出现的问题，隐去私有信息，再提出改进建议。 |
| [themis-arena](skills/themis-arena/SKILL.md) | 按统一的试验预算比较候选方案。默认每个实现的每项确定性检查只跑一次。 |
| [codebase-memory](skills/codebase-memory/SKILL.md) | 通过 codebase-memory MCP 服务追踪调用关系并核对索引覆盖。 |
| [diagnose-command-pipeline](skills/diagnose-command-pipeline/SKILL.md) | 定位命令转义、输入和解析错误，避免重复写入。 |
| [recover-tool-call](skills/recover-tool-call/SKILL.md) | 核实 API 调用的实际结果，再判断能否重试。 |
| [webapp-testing](skills/webapp-testing/SKILL.md) | 使用 Python Playwright 检查本地网页交互与布局。 |

webapp-testing 的说明改写自 Anthropic 的同名技能，附带其服务启动脚本和 [Apache 2.0 许可证](skills/webapp-testing/LICENSE.txt)。

如果客户端只展示技能名，可以直接点名，例如 `$themis-interrogate 审查这个 PR 的 diff，看看有没有回归。` 如果 `codex features list` 中包含 `omit_skill_descriptions`，也可以用 `codex -c features.omit_skill_descriptions=false` 启动一次会话，让模型看到技能描述。

将可信检出中的技能目录逐个软链接到客户端。Codex 和 Gemini CLI 可以共用 `~/.agents/skills`，Claude Code 使用 `~/.claude/skills`。T3 Code 选用底层提供方的目录。以下 Unix 示例会保留已有的同名项。

```sh
skill=themis-verify-project
dest="$HOME/.agents/skills"
src="$HOME/.themis/skills/$skill"
test -f "$src/SKILL.md" && mkdir -p "$dest" && ln -s "$src" "$dest/"
```

在 Themis 仓库外启动新会话，确认每个选中的名称只出现一次。移除时先用 `readlink "$dest/$skill"` 核对目标，只移除指向该来源的软链接，保留源目录。

<a name="standing-authorization"></a>

## 可选启用常驻授权

默认关闭。启用前先看[权限范围与后果](SYSTEM.md#scope-and-authorization)。只在可信检出的 `SYSTEM.md` 旁创建 `AUTHORIZATION.local.md`，每行写一个选择的标识。不要提交此文件。

在装有 Git 和 Python 3.9+ 的 Linux 或 macOS 上，从该检出根目录运行[检查器](scripts/check-grants)，仅在成功时采纳输出的标识。权限不安全时，先核实文件，再把写权限限制为所有者。macOS 还需检查扩展访问控制列表。

```sh
python3 scripts/check-grants
```

其他平台或无法使用检查器时，确认记录是本人所有的普通文件，不含符号链接或重解析点，其他用户不可写。在可信检出根目录，用已清除所有 `GIT_*` 环境变量（包括仓库、索引和路径规格覆盖项）的干净进程执行全部 Git 检查。要求 `git rev-parse --show-prefix` 成功且前缀为空。确认 `git check-ignore --no-index -- AUTHORIZATION.local.md` 成功，且 `git ls-files -- ":(icase)AUTHORIZATION.local.md"` 成功并无匹配。只识别整行匹配的标识。无法核实时不启用常驻授权。删除对应行或文件即可撤销，再用新会话验证。

## 更新与迁移

更换入口前先备份。在可信检出中运行 `git pull --ff-only`。已有的 `SYSTEM.md` 指针仍然有效。直接导入已移除指南的客户端请改为指向这一入口。旧版 `myworkflow` 配置可保留原标记，只替换区块内的内容并清除重复导入。若更换了检出目录，请一并迁移 `USER.local.md`（及本地规则文件）和已启用的授权记录，重新检查授权并做[接入验证](#接入验证)。加载失败时恢复备份。

本仓库也提供两个可跨项目复用的只读检查脚本：[check-commit-policy](scripts/check-commit-policy)（按 `rules/GIT.md` 校验作者、签署与 AI 披露句位置，不安装或覆盖 Git hooks）与 [check-subagent-model](scripts/check-subagent-model)（按 `rules/SUBAGENTS.md` 离线过滤禁用模型及别名并核验实际返回的提供方、模型与输出格式）。

修改本仓库后，在 Linux 上运行 `python3 -B -m unittest discover -s tests`。验证真实负载控制需要[兼容主机](rules/PERFORMANCE.md#launch-a-cpu-only-job)。
