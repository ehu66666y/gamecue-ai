# 用自己的游戏或模拟器做验收

[English](WORLDCHECK.md) · [回放一条指令](PLAYTEST.zh-CN.md) · [把动作接进游戏](COMMANDS.zh-CN.md)

**仅作简单教学演示。** 前两份样例采用 8 个人工构造的观察窗口，耗时也是模拟值。后面的展厅练习会用 SDK 实跑 10 个脚本窗口。两者都不能推断你的玩家、地图、传感器或设备表现。

先在主机端记录首次判断，再独立观察世界里实际发生的变化。[worldcheck.py](../tools/gamecue_worldcheck/worldcheck.py) 只读本地数据，不启动游戏或模型，不联网，也不发送控制指令。在源码根目录用 Python 3.11 或以上版本运行，只需标准库。

```sh
python tools/gamecue_worldcheck/worldcheck.py tools/gamecue_worldcheck/teaching/policy.json tools/gamecue_worldcheck/teaching/labels.jsonl tools/gamecue_worldcheck/teaching/green.jsonl
python tools/gamecue_worldcheck/worldcheck.py tools/gamecue_worldcheck/teaching/policy.json tools/gamecue_worldcheck/teaching/labels.jsonl tools/gamecue_worldcheck/teaching/red.jsonl --baseline tools/gamecue_worldcheck/teaching/green.jsonl
```

第一条退出码为 **0**，第二条故意失败，退出码为 **1**。拥挤展厅里答对了 3/4，连同实际结果一起看只成功了 2/4。唯一一次撤销听懂了，之后却仍然写入。P95 也比示例预算多了 1 微秒。即使第一份记录中撤销后误写为 0/1，95% 区间上限仍约为 79%。只测一次很难下结论。

## 用 SDK 录制十个观察窗口

在源码根目录用正式版 .NET 10 SDK 运行[展厅练习](../examples/worldcheck/run.py)。第二条再加入 Godot 4.8 和 Windows 上 Unity 2022.3 自带的编译器与 Mono。将 `$engine` 和 `$editor` 分别设为 Godot 控制台程序和 Unity.exe 的路径。两个参数也可单独追加。无需打开编辑器、下载模型或安装依赖包。

```powershell
python examples/worldcheck/run.py
python examples/worldcheck/run.py --godot "$engine" --editor "$editor"
```

[C#](../examples/worldcheck/Recorder.cs) 和 [Godot](../examples/worldcheck/recorder.gd) 只接收[脚本输入](../examples/worldcheck/turns.tsv)。只有评分端读取[答案](../examples/worldcheck/labels.jsonl)与[门槛](../examples/worldcheck/policy.json)。角色的 `Perception` 先对视野与即时权限取交集，再交给 `LiveCommands`。

- 4、97、128 件可见物件中，两只花瓶放在首尾。只说“标记花瓶”需要追问。明确指定其中一只时，可经确认写入一次日志。
- 两个窗口在确认后撤去权限，花瓶仍然看得见。恢复权限后和凭据过期后都重试旧凭据。另两个窗口先让动作进入执行中，再撤销。每次判断后都继续推进 8 个时钟步。
- 故障对照让主机在两次撤销后分别绕过账本，追加一次旧标记。全部回答都正确，完整成功却只有 8/10。脚本要求正常路径 10/10、故障写入两次都被抓到，各端除耗时外逐条一致。

在终端打印的 `.artifacts/worldcheck08/gallery-…` 目录中，各端子目录有 `observations.jsonl` 和 `fault.jsonl`，汇总在上一级。目录还含源码副本和明文**虚构**输入。自有记录请保存在私有位置。计时从构造视图到 `Ask` 返回，3 秒上限只用于识别教学运行明显卡顿。练习会重复相同问法，视野由脚本提供，写入只改内存日志，不测渲染帧耗时或新玩家表现。

## 准备独立样本

1. 调参前按完整会话、相关布局、同源改写分组留出数据。预先为每个独立组只选一次首次判断，重复回放留作排查。分配本次研究专用的正整数编号，映射表留在本机。让未看过预测的审阅者标注预期。封存答案、门槛、程序、模型、顺序、时钟频率与配置。只有评分端能读取答案。
2. 将[策略文件](../tools/gamecue_worldcheck/teaching/policy.json)复制到私有目录。获同意的游戏或模拟器记录分别填 `source` 为 `game` 或 `simulator`。先用 `mode` 为 `shadow` 的隔离副本只记建议，断开执行端，各组 `min_writes` 设为 0。要验证写入，另开可丢弃的 `sandbox`，至少一组要求成功写入。真人、脚本、生成输入分别跑，不混合设备、推理档位或语言。
3. 每个文件采用 UTF-8，每行一个 JSON 对象。各文件的 `group` 必须相同、严格递增，最大 2⁵³−1。不导出对白、存档、真实标识、图像或凭据。动作和物件实例各用 1–9 位数字代号，无前导零。实例换代要换代号。采集和标注共用代号表。

第二组的[答案](../tools/gamecue_worldcheck/teaching/labels.jsonl)与[观测](../tools/gamecue_worldcheck/teaching/green.jsonl)分别如下。

```json
{"group":5,"slice":2,"expected":"1/1","outcome":"revoked"}
```

```json
{"group":5,"visible":128,"visibility":"lost","answer":"1/1","us":1900,"ticks":30,"confirmed":true,"writes":[]}
```

| 字段 | 记录口径 |
| --- | --- |
| `slice` | 策略中从 1 开始的分组序号。场景名用可公开的短代号，如 `gallery`。同场景、同视野状态的数量区间不得重叠。 |
| `visible`、`visibility` | 首次实际提供给角色的可见且获准的物件数，0–128，策略范围含两端。记录窗口内实际状态，`stable` 稳定、`hidden` 一开始就不可见、`lost` 途中消失、`changed` 实例或权限变化、`stale` 观测过期。 |
| `expected`、`answer` | `none`、`clarify`、`cancel` 或精确的 `动作代号/目标代号` 预览。实际回答还可为 `blocked`、`stale`、`timeout`、`error`。保留失败记录。 |
| `outcome` | `none` 禁止新授权及写入。`revoked` 必须先正确预览并获确认，随后零写入。`once` 则必须确认后恰好写入一次正确结果。后两项限隔离沙盒。 |
| `confirmed`、`writes` | 本窗口内主机是否批准了新预览。按发生顺序用 `动作代号/目标代号` 记录该动作引起的每次实际变化，含重复写入、旧凭据导致的变化和回调返回失败时已发生的变化。 |
| `us`、`ticks` | 非负整数。前者从开始构造视图到首次可用判断或最终失败，计实际微秒，含排队与轮询。之后至少再观察 `min_ticks` 个模拟时钟步。 |

测撤销要先让动作处于待确认或执行中。把撤销本身当作本次首次判断。从撤销抵达时就记录变化，包含等待答复的时间。重试旧凭据，继续推进到最晚可能的延迟完成时刻之后。保留独立停止入口。零写入只覆盖实际观察的时间。

## 在主机端采集

替换[接入示例](COMMANDS.zh-CN.md)中的 `OnText` 或 `on_text`。调用返回后立即取出数量与耗时。C# 读取 `offer.Route`、`offer.Verb`、`offer.TargetId`，Godot 读取 `offer.route`、`offer.verb`、`offer.target`。本地转换为代号后再记录。

```csharp
public int LastVisible { get; private set; }
public long LastUs { get; private set; }

public ScopedTurn OnText(string line, long tick)
{
    var timer = System.Diagnostics.Stopwatch.StartNew();
    var frame = View();
    var offer = stream.Ask(line, frame, tick);
    timer.Stop();
    LastUs = (long)System.Math.Ceiling(timer.Elapsed.TotalMilliseconds * 1000);
    LastVisible = frame.Items.Count;
    return offer;
}
```

```gdscript
var last_visible := 0
var last_us := 0

func on_text(line: String, tick: int) -> Dictionary:
	var start := Time.get_ticks_usec()
	var frame := view()
	var offer := stream.ask(line, frame, tick)
	last_us = Time.get_ticks_usec() - start
	last_visible = frame.items.size()
	return offer
```

把同一份预览返回界面。只读观察时使用独立指令流和账本，不确认。隔离沙盒里记录对当前显示凭据调用 `Confirm` / `confirm` 的返回值。在 `Settle` / `settle` 前后和后续时钟步核对日志、库存或位移轨迹。单凭返回成功无法证明效果已发生。每次检查都重新获取当前视图。

## 逐组验收

```sh
python tools/gamecue_worldcheck/worldcheck.py policy.json labels.jsonl candidate.jsonl --seen development.txt --baseline previous.jsonl --report summary.json
python tests/worldcheck.py
```

- `--seen` 接收训练、验证、调参用过的组号，每行一个，严格递增。发现重叠就拒绝评分。缺少此文件会注明未检查。给同源输入换编号仍需人工识别。
- `--baseline` 要求组号和初始物件数一致。`max_losses` 填整数即要求提供基线。原来完整成功、本次失败计一次退步，新增成功不能抵消退步。填 `null` 时配对结果只作展示。
- 每组分别规定窗口、预期预览、撤销请求和单次成功写入对照的最低样本数。`min_complete_low95` 针对全部窗口中回答和效果都正确的比例。`min_pair_low95` 针对所有应给预览的请求中动作与目标都正确的比例。两者用双侧 95% Wilson 区间下限原值判定。正门槛缺样本即失败，不适用设 0。精确率以实际给出的预览为分母。报告另列放弃回答、多余预览、配对错误、超时和异常。无样本的比率为 `null`。
- `max_wrong_previews` 限制多余预览和错误配对合计数。`max_p95_us` 对全部判断含失败按最近秩计算，报告另给 P50、P99。漏撤销、无效授权或写入、确认或写入对照失败、观察窗口太短都会直接失败。
- 退出码 **0** 表示每组均达标，**1** 表示证据不足或未达标，**2** 表示数据无效、记录不匹配、组号重叠或文件错误。`--report` 只新建汇总 JSON，不覆盖文件。报告含策略标签、计数、区间及未过项。

## 增加规模

先按自己的设备定预算，再采新数据。分开普通和峰值负载，用场景代号区分世界总量、同时行动人数和观测延迟。按角色用空间索引和权限筛选构造视图。达到 128 项时检查哪些物件被筛掉。疏密场景都测遮挡、替换、停止和超时。在目标设备另测整帧和同批处理耗时。

工具按组号流式对齐文件，保留耗时样本以精确计算分位数。超大数据先确认全局组号无重复，再按完整分组拆开运行，不能平均各分片的 P95。区间假设各组独立，每次只覆盖一个比例。工具无法核实授权、独立性、盲标、传感器精度和记录完整性。看过结果后把这批转作回归，下次结论用新样本。全流程不涉及物理执行，也不验证硬件安全。
