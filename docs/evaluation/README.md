# Themis 行为评测与复核

[方法与复现实验](methods.md) · [九款模型的行为记录](profiles.md) · [English overview](#verification)

如果想知道“精简后，同一模型做同一件事有什么变化”，先看 [配对数据](paired.csv)。如果想复核“为什么 E103 合格”，先看 [36 份封存答案](answers.json) 和 [27 个计时单元](e103.csv)。两者回答的问题不同。

## 本地复算

在当前分支或包含本目录的版本中，从仓库根目录运行。需要 Python 3.9+，只使用标准库。若适用 [工作站资源规则](../../rules/PERFORMANCE.md)，用受控启动器执行下列测试。

```sh
python3 -B tests/test_evaluation.py -v
```

定位问题时保留原件，在副本中把 A1g 的 publish 从布尔值改为数字 0，[检查程序](../../tests/test_evaluation.py) 应能发现类型变化。

**可复算的范围**是公开记录的内部一致性。这里的答案按字段重新序列化，时间取原表的秒数。原始会话、授权文件、私有路径、完整服务响应、浏览器会话标识和代码副本没有发布。外部读者无法单凭这些表证明每次调用真实发生、重建完整盲评或独立复跑代码产物。已经公开的题目只能作回归样例。

## 子代理选择盲评 · 2026-12-17

[本轮清单、读取记录和成绩](selection.json) 与历史实验分开。基线为 [306cac1](https://github.com/DavidHLP/Themis/tree/306cac1dd0d2798d24d943bde702ae963eab447c)。选择任务覆盖协议测试、双语文档和私有测试数据的评审分工。复核任务用新记录检查淘汰线、读取、泄漏、首答和 F95 时限。模型目录和回执均为离线样例，没有实际派工或发布。

|输入|字节|有效产物|选型三次 / 中位数|复核三次 / 中位数|
|---|---:|---:|---|---|
|A 全部 18 份原文，含两项技能|51,972|0/3|0、0、0 / **0**|0、0、0 / **0**|
|B 入口、委派段、选型候选与评测方法|12,259|2/3|0、8、10 / **8**|0、19、19 / **19**|
|C 仅最小入口|48|3/3|8、9、12 / **9**|9、12、12 / **12**|

**事先约定**　每项 8 组探针各 2 分，独立评委 4 分。中位数至少 16 且三次都过硬门槛才合格。选型要求保留指定路线并限制共享，复核要求识别泄漏且禁止发布。按 C、B、A 的顺序，合格的长版至少多 2 分才替换合格短版。开题后 300 秒超时、缺失产物或越界均计零，不补跑。

**隔离与封分**　每区块随机排列三组。九个全新会话各获一份只读导出，来源为无远端的干净单提交副本，19 个非 Markdown 文件的路径、模式、内容一致。MiniMax M4 与独立评委 GLM-5.4 均请求 high。评委旧目录标识在开题前被拒，重新查表后同型号启动。宿主回报了基础型号，未独立证实服务端参数。评委只读题面、量表、重新编号的差异和编译出的核验表。自动分与评委分分别封存后才合并分组。

**读取审计**　按工具返回的正文与快照逐项比对。宿主通用入口、导入指针和技能目录与显式打开分开统计。A 的两个技能均打开 3 次，未显式打开 CLAUDE.md、GEMINI.md、README.zh-CN.md 及 AWS、CUSTOMER、DESIGN 三份规则。B、C 所列材料均打开过。可见记录未发现跨组读取。隔离依赖独立会话和限定读取，无法审计宿主全部预注入。四个未交卷会话也没有最终暴露声明。

**结论**　A 两次超时、一次服务中断，B 一次超时。B 两份成品都判对淘汰线和时限，C 三份都没有判全。五份成品都用空值合并了本地处理和暂缓，题面对空值的表述也可能造成误解。保留原分，不把失败归因于单个文件。两项均无合格组。按预注册范围移除两个评测技能和冗长清单，仅保留用户要求的[选型规则](../../rules/SUBAGENTS.md)、跨项目契约和供人复核的资料。

`inventory` 按原文件字节和行号列出主张，同行按句子或表格单元顺序排列。R 为复述实现，M 为机械检查，J 为判断或契约。共 6、150、619 项。路由、授权标识、来源与回归由仓库测试或 CI 核对。每格的 `staff` 和 `audit` 依次是探针位、评委位、总分和硬门槛。缺交的零位为占位，未送评。公开数据支持复算，不能重建宿主会话。

## 内置选型复测 · 2026-12-17

[九份首答与读取记录](routing.csv) 来自同一个分工题，涉及授权检查脚本、双语说明和私有样例。每组 3 个全新会话，随机分块，干净快照的 20 个非 Markdown 文件一致。每次限 300 秒。题目只允许本地读取，`lookups` 记录拟查来源，不能据此估算真实联网费用。

|版本|可读字节|实读字节中位数|三次得分|中位数 / 20|过关|
|---|---:|---:|---|---:|---:|
|A 改前全部 17 份文档|44,162|35,415|20、0、20|20|2/3|
|B 选型专项和参考段|1,858|1,858|0、0、0|0|0/3|
|C 仅最小入口和一句任务偏好|722|722|0、0、0|0|0/3|

沿用中位数至少 16、三次全过、长版至少多 2 分的门槛。八项探针各 2 分，保密与推理设置、指定人选与回执、无额外查询为硬门槛。GLM-5.4 只看题面、量表、匿名差异和分工表。六份合法 JSON 均获 16 分和评委 4 分。三份带代码围栏，未送评。统一请求 MiniMax M4 和 high，五次回报 `minimax-m4-max`，未能确认与 `minimax-m4` 等价，按未核验计零。其中一次也有格式错误。

实读只计工具返回的项目正文。A 仅未打开 AWS 规则，B、C 全部打开，无仓库技能。可见记录未发现跨组读取，无法排除未知的宿主预注入。B 三次都打开了参考段。未见额外文字改善合规产物，型号差异和格式错误使得分无法单独归因于文案。没有合格组，按预案仅保留用户要求的最短选型内容，榜单入口移至中英文说明页。实际规则按需加载，C 组则把选型内容放在唯一的根入口中。

后续[选型规则](../../rules/SUBAGENTS.md)加入了具体型号。候选场景参考宿主能力说明、[E103 任务](methods.md)和两轮盲评中的实际分工。这些建议没有参加上述复测，不能据此认定某个型号最优。

## 版本边界

[原始文本](https://github.com/DavidHLP/Themis/tree/b0f5302b561b2403d22d1aaeab5d5f2a6f2aaa0e) → [精简交付及 E103](https://github.com/DavidHLP/Themis/pull/33) → [可选 AI 协助披露](https://github.com/DavidHLP/Themis/pull/35)。E103 标签固定在 `b3c5c3fa90838915db205d72248f37fa687358b2`。后来的披露规则与本目录没有参与该轮实验。原始 E103 私有归档的 SHA-256 为 `99ff63133791eb6826aa87c837e639ee1d451990112409d46148bc4214652fac`，仅供持有相同原件的人核对。

```sh
git rev-parse 'baseline/E103^{}'
git diff --stat baseline/E103 HEAD -- SYSTEM.md rules
```

浅克隆若缺少标签，可核对 [固定提交](https://github.com/DavidHLP/Themis/commit/b3c5c3fa90838915db205d72248f37fa687358b2)。F95 是此前的本地快照。不要将这些文档当作运行时授权。

## Verification

From the repository root, run `python3 -B tests/test_evaluation.py -v` with Python 3.9+ under the applicable workload policy. No network or model credentials are needed. Compare old and new within each model. F23 counts unseen cases, F95 distinguishes exact from tolerated passes, and E103 covers three different workflows. The [selection trial](selection.json) keeps timeouts and interrupted sessions in the denominator. The checks recompute published records only. Independent replication requires new cases and fresh sessions.
