# 场景指代盲评

[English](README.md) · [运行时规则](../../docs/SCENE-REFERENCE.zh-CN.md)

本工具测量在宿主已经要求澄清的情况下，公开别名和二维网格分别能帮助判断多少次。两端使用 `7a79619` 对应的 SceneReference 实现。程序不加载模型，不对外发请求，也不执行游戏动作。

## 用自建样例检查评测流程

```powershell
python -B benchmarks/spatial08/pilot.py
```

这条命令只用临时生成的 6 个场景和 192 条双语请求，覆盖候选范围、缺失属性、超长输入、输入变动、错误答案顺序、封存文件被改、重新计算摘要后仍不一致的策略，以及只有名称的运行方式。预试中的历史模型结果也是人工构造的，只用于验证评测流程。

从仓库根目录运行。需要本机已有 Python 3.10 及以上版本、.NET 10 SDK 和 Godot 4.8。默认寻找 `.artifacts/godot-4.8` 中的控制台程序，也可通过 `--godot` 指定路径。临时工程在 `.artifacts/spatial08` 下构建，关闭 NuGet 包来源。C# 库使用 C# 8 和 .NET Standard 2.1。工作目录里有本轮允许范围内的明文输入，正常结束时会一并清理。

## 先固定公开布局

独立作者在看到任何请求前，只依据 `worlds.json` 提供布局。布局是一个数组，6 个场景的顺序与原文件一致。场景对象只有 `id` 和 `items` 两个字段。每个物件用原有的 ID 和顺序。下面是一条虚构物件记录。

```json
{
  "id": "sample04",
  "x": 1,
  "y": 0,
  "zh": [["玻璃"], ["环", "圆环"]],
  "en": [["glass"], ["ring", "loop"]]
}
```

X 向右增大，Y 向下增大。单轴整数坐标范围为 −32767 到 32767。每种语言提供 1 到 8 组属性，每组放 1 到 8 种公开说法。缺少坐标、属性或其值不合规时，依赖这些数据的方案会在受影响的请求上弃答。身份或顺序对应不上时终止评测，以免把布局配给错误对象。

可先生成一份独立的布局回执。以下步骤只读场景和布局。请另行保存回执摘要和作者记录。摘要能核对文件是否变化，无法证明作者第一次看到请求的时间。

```powershell
python -B benchmarks/spatial08/study.py --panel $worldsOnly --layout $layoutFile --pin-layout $receipt
```

## 先封存，再评分

使用 [project.py](../semantic08/project.py) 生成的公开目录，里面应有 `worlds.json`、`masked.json` 和 `routes.json`。若要和历史决策比较，还需要 `projection.json` 及当时生成该投影所用的匿名 `advice08-v1` 结果。两个引擎都只能收到当前请求、语言、动作类别、共用名词、固定前缀、获准选项的公开名称，以及对应实验组可用的属性和格子。真实身份、范围外的物件、宿主判断和历史模型输出都不送入引擎。

```powershell
$common = @('--panel', $projected, '--layout', $layoutFile, '--receipt', $receipt, '--advice', $anonymousPredictions)
python -B benchmarks/spatial08/study.py @common --capture $newRun
$sha = (Get-Content -LiteralPath (Join-Path $newRun 'seal.json') -Raw | ConvertFrom-Json).rawSha256
python -B benchmarks/spatial08/study.py @common --check $newRun --expected-sha $sha
```

没有回执时删去 `--receipt` 及其值。无需历史对照时删去 `--advice` 及其值。省略 `--layout` 和 `--receipt` 时，引擎只运行公开全名组。各步骤使用相同输入。封存目标必须是新目录，**拿到答案前**请在独立位置保存程序输出的 SHA-256。

```powershell
python -B benchmarks/spatial08/study.py @common --score $newRun --labels $key --expected-sha $sha
python -B benchmarks/spatial08/study.py @common --check $newRun --labels $key --expected-sha $sha
```

封存阶段拒绝 `--labels`。单独使用 `--check` 不读取答案或评分报告。评分时先检查封存摘要、实现和输入文件、覆盖条数、两端一致性、候选倒序结果以及策略重算，全部通过后才打开明确指定的答案。每条答案使用 `[world, lang, text, route, target, group]`，前三项按位置与匿名请求完全一致。无需预览时，目标填 `null` 或空字符串。评分只首次写入 `report.json`，之后带答案复核时会逐字节比较重算结果。

## 预先固定的方案

只处理投影中路线为 `clarify`、原因为 `ambiguous` 或 `no_target`、且至少有两个不同获准候选的请求。宿主已给出的预览、取消、空范围和其他路线均原样保留。动作前缀按类别和语言固定为 `bring`、`拿来`、`递给我`、`inspect`、`检查`。共用名词来自宿主，不从请求中提取新词。

| 方案 | 名称和属性 | 坐标 |
| --- | --- | --- |
| `grammar` | 宿主原判断 | 由宿主决定 |
| `labels` | 每个公开全名只作一个字面特征 | 不提供 |
| `grid` | 同样的公开全名 | 提供 |
| `aliases` | 只用独立作者给出的属性组 | 不提供 |
| `scene` | 只用独立作者给出的属性组 | 提供 |

比较 `grid` 和 `scene` 可在相同网格上测量词表的影响。比较 `aliases` 和 `scene` 可在词表不变时测量坐标的影响。作者提供的词表替换全名特征，程序不会擅自拆分名称补词。

每次都新建请求、选项和候选绑定，再调用原有投票接口。评测显式使用单票门槛，单独测量这份建议的效果。SDK 默认门槛保持原样。反转候选顺序后，必须仍然指向原来的物件，或者两次都弃答。计时包含绑定、发布、投票及有票时的本地计划生成。额外的诊断与倒序验证不进入计时。`--passes` 可设置每组每条请求的重复次数，范围为 2 到 20，默认 5 次。p50 和 p95 只统计符合复核条件的请求，不含宿主采样、启动或历史模型时间。

若提供历史结果，`bge` 按最低分 7200、分差 500 复算。`selective` 在 BGE 无把握时使用已存档的复核结果。`hybrid` 保留明确的 BGE 判断，在 BGE 弃答时使用 `scene`。`hybrid_selective` 仅在两种本地方法都弃答时才使用历史复核结果。`agreement` 要求两种本地建议给出同一目标。所有比较都复用同一次历史观察，不运行编码器或语言模型。减少的复核条数只代表假设能少派发多少请求，不能换算成实测延迟收益。

## 阅读报告

`raw.json` 保存摘要、候选范围内的数值下标、计时和固定诊断代码。下标为 −1 时保留宿主判断。`seal.json` 保存预测的校验摘要。`report.json` 的 `all` 保留全部 192 条，`eligible` 另列有资格复核的子集。两者分别统计路线及目标完全正确、应该预览、正确预览、不该预览却预览、选错目标和漏掉预览的次数。`wrong` 是不该预览和选错目标之和。弃答保留在分母中。`flips` 区分纠正、误改和改了仍错的次数，并按本地证据拆分。`capture.coverage` 汇总弃答原因，`capture.time` 给出耗时，`capture.archive` 给出冲突和假设需要的复核量。按语言和编号分组的统计不会写出组名或请求原文。
