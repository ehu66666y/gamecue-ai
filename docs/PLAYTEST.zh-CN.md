# 用自己的场景回放 LiveCommands

[English](PLAYTEST.md) · [把指令接入游戏](COMMANDS.md)

在游戏接入动作之前，可以用玩家说过的话和当时能看到的物体，检查角色会提出什么建议。在**源码仓库根目录**运行下列命令。需要 Python 3.10 或以上版本、Python 标准库和至少一个已安装的运行环境。

```sh
python scripts/check_commands.py examples/command-check.json --dotnet
python scripts/check_commands.py examples/command-check.json --godot godot
python scripts/check_commands.py examples/command-check.json --godot godot --dotnet --min-exact 1 --max-differences 0 --report check.json
```

- `--godot` 后面填 PATH 中的 Godot 4.8 可执行文件名，或用引号括起完整路径。Windows 选以 `_console.exe` 结尾的程序，Linux 选可执行文件，macOS 可用 `"/Applications/Godot.app/Contents/MacOS/Godot"`。
- `--dotnet` 需要 PATH 中已有稳定版 .NET 10 **SDK** 和对应的目标框架包。它测的是 .NET 10 下的 C# 实现。Unity Mono、IL2CPP 和真机性能需要在目标环境另测。
- 同时指定两个参数会逐行比对。脚本把仓库内的运行时代码和回放驱动复制到独立临时工程，SDK 构建时清空包源。输入文件只提供数据。每行独立调用一次 `Ask`，不会确认或结算动作、调用游戏回调或加载自定义驱动。

## 准备回放数据

把[双场景示例](../examples/command-check.json)复制到私有目录，用 UTF-8 JSON 写三部分数据。

1. **worlds** 中每个场景对应一次固定观测。填写唯一的 `id`、角色 ID `actor`、可选的称呼 `addresses`（最多 16 个）、动作字典 `verbs`（1 到 128 个动作，每个动作 ID 对应 1 到 32 种说法）和可见物体 `items`（最多 128 个）。需要识别的说法要明确列出，ID 不会自动充当别名。
2. **turns** 中每行填写唯一的 `id`、场景 ID `world` 和玩家原话 `text`。如果角色刚问过“检查哪个浮标”，就把当前回答的 `offeredVerb` 填成 `inspect`。平常省略这个字段。上一行不会自动给下一行提供上下文。
3. **expected** 按每行的 ID 给出唯一答案。闲聊或无当前请求用 `none`，撤销用 `cancel`，还需追问用 `clarify`，应该预览某个动作时写当前对象允许的 `动作ID/对象ID`，例如 `inspect/red`。也可以把 `expected` 里面的映射单独保存为 JSON 文件，从输入中移除整个 `expected` 字段，然后加上 `--labels answers.json`。

每个物体必须有场景内唯一的 `id`、显示名 `label`、1 到 32 个当前允许执行的 `verbs`，以及四个测量值。`distance` 和 `player_distance` 分别是到角色和玩家的距离，单位一致且非负。`horizontal` 向右递增。`alignment` 取 −1 到 1，1 表示正对目标。回放格式要求四项齐全，未知值不要随便填零。可选字段有 `names`（最多 16 个别名）、`tags`（最多 32 个 ID）和 `generation`（默认为 1，最大 2⁵³−1）。

ID 用 1 到 64 个 ASCII 字母、数字、点、下划线或连字符。文本必须是非空单行纯文本。按 UTF-16 代码单元计，玩家原话最多 256，显示名最多 128，别名最多 64。别名首尾不留空白。文本里不要写控制字符、尖括号、连续三个反引号或内部保留字符 U+E000 至 U+E002。

**指代规则会改变正确答案。** 默认先按动作权限筛选候选对象。示例码头里，玩家说“Mark the nearest buoy.” 时，只有金浮标允许标记，因此会预览标记金浮标。加上 `--strict-reference` 后，角色先找到离自己最近的红浮标，发现它不允许标记，就返回 `clarify`。请按游戏采用的规则选择模式并标注答案。两种模式都需要游戏提供可见物体和各自的权限。

## 看懂结果

终端分别列出每个运行环境的结果。`--report 路径` 会新建 JSON 报告，已有文件不会被覆盖。`errors` 和 `different_rows` 中的序号都从 **turns 的第 1 条**算起。单端运行时 `different_rows` 为 `null`。双端运行时空数组表示所有行的路由和预览配对都相同。两端也可能给出同一个错误答案。

| 阈值 | 衡量内容 |
| --- | --- |
| `--min-route` | 全部行的路由正确率，所有预览都算作同一类路由。 |
| `--min-exact` | 全部行完全答对的比例，预览还要求动作和目标都正确。 |
| `--min-pair` | 应当预览的行中，动作与目标同时正确的比例。漏掉的预览也计入分母。 |
| `--min-cancel-recall` | 应当撤销的行中，正确识别撤销的比例。 |
| `--max-false-previews` | 应当闲聊、撤销或追问，却给出预览的次数。 |
| `--max-wrong-targets`、`--max-wrong-verbs` | 当预期和实际都是预览时，分别统计选错目标、认错动作的次数。 |
| `--max-p95-us` | 每个运行环境的 p95 耗时上限，单位为微秒。 |
| `--max-differences` | 两端允许出现不同决策的行数。不比较耗时和原因措辞。 |

比例填 0 到 1 之间的数，次数填非负整数。没有对应样本的比例在终端显示短横线，在 JSON 中为 `null`。主动给它设阈值会判为失败。所有选中的运行环境都要过线。退出码 **0** 表示回放完成且通过了已设阈值。未设阈值时，误判只做记录。退出码 **1** 表示有阈值未达标，**2** 表示输入、运行环境或报告路径有问题。

p50、p95、p99 统计每次 `Ask` 的耗时，包括首次调用，排除引擎启动、场景构建和生成报告。将耗时升序排列后，用样本数乘以分位数，向上取整得到从 1 开始的名次。样本量很小时，高分位可能就是最大值。

**隐私和测试范围。** 只有评分脚本读取答案。临时工程里的驱动输入和输出包含玩家原话，正常退出时会清理，请使用私有临时目录。终端和报告不写原话和物体名称。内置样例适合日常回归。要估计新玩家的表现，先留出独立标注、来自其他玩家和场景的会话，冻结规则和运行时后再测试，记录样本量和失败情况。用过这些失败样本调规则后，下次独立测评要换新数据。

运行 `python tests/check_commands.py` 可做快速 Python 检查。加上与回放相同的运行环境参数，还会实测两种指代策略和一次刻意触发的阈值失败。
