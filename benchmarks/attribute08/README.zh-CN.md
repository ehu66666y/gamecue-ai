# 场景属性证据配对盲评

[English](README.md) · [投影和布局格式](../spatial08/README.zh-CN.md) · [C# 接口](../../packages/com.lsm.gameai/Runtime/AttributeEvidence.cs) · [Godot 接口](../../godot/addons/gamecue_ai/attribute_evidence.gd)

本实验衡量，在宿主已划定的可操作范围内，额外一份属性证据能改善多少判断。预先指定的主方案为 **hybrid**。只有一个来源给出建议，或者两个来源指向同一目标时，采纳该建议。两个来源选中不同物件时，保留原来的追问。测量程序没有执行器、模型或网络传输接口，任何投票都不能让游戏执行动作。

## 复现实验

从仓库根目录运行。需要 Python 3.10 及以上版本、.NET 10 SDK、Godot 4.8。C# 端以 C# 8 编译 .NET Standard 2.1 运行库。若 Godot 控制台不在默认的 `.artifacts/godot-4.8` 下，可用 `--godot` 指定本机路径。工具无需下载包或调用模型。

```powershell
python -B benchmarks/attribute08/pilot.py
```

预试在 `.artifacts/attribute08` 临时目录中生成独立的虚构场景和模拟历史决策，检查统计分母、两端一致性、对照变化、失效绑定、篡改检测、答案对齐和重算。预试结果仅用于检验评测流程。

### 在拿到答案前固定输入和策略

沿用同一份[匿名投影](../semantic08/project.py)、独立作者事先写好的布局及回执，还有生成该投影时用的匿名 `advice08-v1` 结果。回执必须同时匹配布局和 `worlds.json`。投影必须与历史预测对应。以下变量里不应包含答案。

```powershell
$common = @('--panel', $projected, '--layout', $layoutFile, '--receipt', $receipt, '--advice', $anonymousPredictions)
python -B benchmarks/attribute08/study.py @common --freeze $policy
python -B benchmarks/attribute08/study.py @common --policy $policy --capture $newRun
$sha = (Get-Content -LiteralPath (Join-Path $newRun 'seal.json') -Raw | ConvertFrom-Json).rawSha256
python -B benchmarks/attribute08/study.py @common --policy $policy --check $newRun --expected-sha $sha
```

策略文件和运行目录均使用新路径。**拿到答案前**单独保存两次打印的校验摘要。固定策略时记录实现文件、SDK、公开输入、发送给引擎的实际内容、对照方式、主方案和计时次数，不拟合任何参数。即使省略独立策略文件，封存步骤仍会先写出 `policy.json`，然后才调用两个引擎。中途失败时可能留下只有策略文件的目录。保留原目录，重试请另选新目录。

### 拿到答案后再评分

```powershell
python -B benchmarks/attribute08/study.py @common --policy $policy --score $newRun --labels $key --expected-sha $sha
python -B benchmarks/attribute08/study.py @common --policy $policy --check $newRun --labels $key --expected-sha $sha
```

单独运行 `--check` 不会自动查找或读取答案。固定策略和封存阶段拒绝 `--labels`。评分先复核代码与输入摘要、已封存预测、投票、对照检查和策略重算，再读取明确指定的答案。每行使用 `[world, lang, text, route, target, group]`，前三项与匿名请求逐位对齐。`report.json` 只创建一次，后续带答案复查时逐字节核对重算结果。复查与评分只需 Python、同一份代码和已记录的输入文件。

## 预先约定的方案

共 192 条请求。只处理投影中路线是 `clarify`、原因是 `ambiguous` 或 `no_target`、且至少有两个不同获准选项的请求。宿主已给出的预览和其余所有路线保持原样。引擎只接收范围内的公开名称、预先编写的别名组、本轮文本、语言、通用动作前缀、共用名词和相应的网格。不会从请求中提取命名规则。未发布或无效的证据必须弃答。暂存目录中有明文输入，程序正常退出时清理。

| 方法 | 符合复核条件时如何判断 |
| --- | --- |
| `grammar` | 保留宿主原有追问。 |
| `bge` | 复算已存档的 BGE 选择，最低分 7200，分差 500。 |
| `selective` | BGE 无明确结果时使用存档的复核结果。 |
| `aliases` | 只提供作者编写的属性组，不提供坐标。 |
| `scene` | 在相同属性组上增加观察到的网格。下列方案都用它作为属性建议。 |
| `attribute_first` | 优先属性建议，弃答时用 BGE。 |
| `bge_first` | 优先 BGE，弃答时用属性建议。 |
| `agreement` | 仅当两者都明确指向同一目标时采纳。 |
| **`hybrid`** | 采纳单方建议或双方一致的建议。意见冲突或双方均弃答时保留原追问。 |
| `hybrid_selective` | 同样否决冲突，仅在两者都弃答时使用存档的复核结果。 |

原始选择用本轮允许范围内的相对下标表示。−1 表示保留宿主结果。单独测量一份本地建议时，显式设置一票门槛。各组合策略均从同一批已观测结果重算。存档复核条数只能反映假设需要多少次派发，无法据此推算实测延迟收益。

## 对照检查

每次计时都创建全新的请求和候选绑定。引擎核对解析结果、投票和本地计划。Python 另根据定点分数、最低分和分差重算选择。两端诊断和投票必须一致。

- 反转候选排名，再单独反转请求数组并保持原排名。
- 在坐标范围内平移完整网格。能够调整顺序时，分别反转组内别名和属性组顺序。所有变换均需保持同一目标，换回原顺序后的分数向量也必须相同。
- 将同一批公开数据放进另一个请求对象，检查旧绑定是否失效。还要检查缺行、重复行、未绑定行和未发布行。新请求必须拒绝旧票。两种解析方式共用 `scene_reference` 来源，同一来源的第二票必须导致计划无效。`snapshotChecks.staleBallot` 和 `snapshotChecks.sameFamily` 只统计原本有投票的样本。
- 各引擎按实验组报告 p50 和 p95 微秒耗时，包含重新绑定、发布、投票以及有票时的本地计划生成。计时不含额外诊断、变换对照、启动、宿主采样或历史模型运行。固定策略时可用 `--passes` 指定重复 2 到 20 次，默认 5 次。

## 如何看配对结果

`all` 保留全部 192 条。`eligible`、`language`、编号分组 `group` 都保留弃答。正确预览必须同时选对目标。`wrong` 和 `false_previews` 都统计不应预览却给出预览、应该预览但选错目标这两种错误。`missed` 表示应该预览却未给出预览。`declined` 表示在可复核请求中仍然选择追问的次数。`flips` 覆盖 45 组两两比较，区分纠正、误改、改变后仍错以及新增和减少的错误预览。配对差值会与总数核对。`capture` 汇总每组投票原因、计时分布、两种信号的组合、绑定检查和对照样本数。报告不写请求原文、真实物件身份或答案分组名称。
