# Themis 行为评测与复核

[方法与复现实验](methods.md) · [九款模型的行为记录](profiles.md) · [English overview](#verification)

如果想知道“精简后，同一模型做同一件事有什么变化”，先看 [配对数据](paired.csv)。如果想复核“为什么 E103 合格”，先看 [36 份封存答案](answers.json) 和 [27 个计时单元](e103.csv)。两者回答的问题不同。

## 本地复算

在当前分支或包含本目录的版本中，从仓库根目录运行。需要 Python 3.9+，只使用标准库。若适用 [工作站资源规则](../../rules/PERFORMANCE.md)，用受控启动器执行下列测试。

```sh
python3 -B tests/test_evaluation.py -v
```

[检查程序](../../tests/test_evaluation.py) 核对清单与淘汰线、同模型配对、F23 留出题、F95 分阶段时限和容差、E103 的字段类型与值、交接和时间。成功应显示 OK。定位问题时保留原件，在副本中改一个字段，例如把 A1g 的 publish 从布尔值改为数字 0，再运行应失败。

**可复算的范围**是公开记录的内部一致性。这里的答案按字段重新序列化，时间取原表的秒数。原始会话、授权文件、私有路径、完整服务响应、浏览器会话标识和代码副本没有发布。外部读者无法单凭这些表证明每次调用真实发生、重建完整盲评或独立复跑代码产物。已经公开的题目只能作回归样例。

## 项目专属技能

在支持仓库技能的客户端，从本项目开启新会话。其他客户端可直接读取下列文件。无需把技能装到个人目录，也不要将评测材料导入共享 SYSTEM.md。

- [themis-ablation](../../.agents/skills/themis-ablation/SKILL.md) — 试问「用 `$themis-ablation` 复算 A/B/C 淘汰结果，列出即使零读取也要保留的契约」。
- [themis-acceptance](../../.agents/skills/themis-acceptance/SKILL.md) — 试问「用 `$themis-acceptance` 解释为什么 F95 通过 27 格但只全对 25 格，复核 E103 的 C1」。

## 版本边界

[原始文本](https://github.com/DavidHLP/Themis/tree/b0f5302b561b2403d22d1aaeab5d5f2a6f2aaa0e) → [精简交付及 E103](https://github.com/DavidHLP/Themis/pull/33) → [可选 AI 协助披露](https://github.com/DavidHLP/Themis/pull/35)。E103 标签固定在 `b3c5c3fa90838915db205d72248f37fa687358b2`。后来的披露规则与本目录没有参与该轮实验。原始 E103 私有归档的 SHA-256 为 `99ff63133791eb6826aa87c837e639ee1d451990112409d46148bc4214652fac`，仅供持有相同原件的人核对。

```sh
git rev-parse 'baseline/E103^{}'
git diff --stat baseline/E103 HEAD -- SYSTEM.md rules
```

浅克隆若缺少标签，可核对 [固定提交](https://github.com/DavidHLP/Themis/commit/b3c5c3fa90838915db205d72248f37fa687358b2)。F95 是此前的本地快照。不要将这些文档当作运行时授权。

## Verification

From the repository root, run `python3 -B tests/test_evaluation.py -v` with Python 3.9+ under the applicable workload policy. No network or model credentials are needed. The two linked skills are in English. Compare old and new within each model. F23 counts unseen cases, F95 distinguishes exact from tolerated passes, and E103 covers three different workflows. The checks recompute published records only. Independent replication requires new cases and fresh sessions.
