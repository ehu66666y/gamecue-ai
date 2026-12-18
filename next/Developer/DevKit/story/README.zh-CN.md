# 老师该在什么时候竖起食指？

[English](README.md)

证明刚讲完，一名学生还皱着眉。老师平时习惯竖起食指强调关键一步，这时或许就会做这个动作。到了隔壁房间，老师只是轻声打招呼，双手自然放着也很合适。

`StoryAdvisor` 每次最多建议一个装饰性动作。开发者提供剧情状态、动作清单和角色倾向，游戏决定是否播放、如何播放、何时中断以及怎样存档。每个实例只服务于一个世界、一个存档中的一名角色，所有操作都在游戏线程上执行。这个类不做文件读写、不运行模型，也不会移动角色或改变玩法状态。

## 先试一句台词

示例使用固定回复，方便在没有模型时检查流程。实际回复可能过几帧才到。游戏确认动作是否真正显示出来后，再调用 `Receipt` 或 `receipt`。

### C# 8 和 Unity

```csharp
using LSM.GameAI;

public sealed class TeacherCue
{
    readonly StoryAdvisor teacher = new StoryAdvisor("school", "slot3", "tutor",
        new[] { "index_raise", "small_nod" },
        traits: new[] { "emphasizes_with_index" });

    public StoryAdvisor.Ticket PrepareLesson()
    {
        teacher.Update(100, "classroom", "proof_ready", "explain_key_point", "firm",
            speaking: false, preparing: true);
        teacher.Observe(100, "pupil_confused");
        return teacher.Request(1100);
    }

    public string EnterLine(StoryAdvisor.Ticket turn)
    {
        teacher.Update(1500, "classroom", "proof_ready", "explain_key_point", "firm");
        return teacher.Resolve(turn, 1500, "{\"choice\":1}", hostAllows: true);
    }

    public bool Receipt(StoryAdvisor.Ticket turn, long nowMs, bool visible) =>
        teacher.Report(turn, nowMs, visible);
}
```

### Godot 4.8

```gdscript
extends RefCounted
const Advisor := preload("res://addons/gamecue_reader/story_advisor.gd")
var teacher := Advisor.new("school", "slot3", "tutor",
    ["index_raise", "small_nod"], false, ["emphasizes_with_index"])

func prepare_lesson() -> Advisor.Ticket:
    teacher.update(100, "classroom", "proof_ready", "explain_key_point", "firm", false, false, true)
    teacher.observe(100, "pupil_confused")
    return teacher.request(1100)

func enter_line(turn: Advisor.Ticket) -> String:
    teacher.update(1500, "classroom", "proof_ready", "explain_key_point", "firm")
    return teacher.resolve(turn, 1500, '{"choice":1}', true)

func receipt(turn: Advisor.Ticket, now_ms: int, visible: bool) -> bool:
    return teacher.report(turn, now_ms, visible)
```

动作 ID 可以自定义。将每个 ID 固定映射到一个装饰性动画、混合通道或 `GesturePlayer`。姿势参数、播放序号、重复次数和玩法逻辑全部由游戏掌握。返回空字符串时，这张请求单已经结束。如果过场或骨骼状态不允许动作，即使模型给出有效回复，也要在 `Resolve` 中传入 `false`。

## 接入后台模型

1. 游戏状态变化时和采纳回复前，调用 `Update(nowMs, scene, plot, beat, tone, speaking, paused, preparing)`，时间使用单调递增的毫秒值。角色从准备说话转为正式开口时，场景、剧情、台词段落和语气四个标记应保持一致。相邻台词用不同的段落标记。角色安静时仍能记录观察，暂停期间停止记录。
2. 角色感知到一件由开发者定义的事，调用一次 `Observe`。先观察，再 `Request`。新观察会让尚未答复的请求失效，已经采纳的动作仍能上报是否真正播放。
3. `Request(nowMs, ttlMs)` 返回请求对象或空值。默认 3500 毫秒有效，可选 1 到 15000 毫秒，达到截止时间即失效。游戏线程应当把**原请求对象**和后台任务对应保存。显示字段和代数编号都不能代替对象本身。
4. `StoryWorker` 就绪后，调用 `worker.Submit(StoryAdvisor.Instructions, turn.Prompt, turn.Choices.Length, 3500)`。Godot 对应 `worker.submit(Advisor.INSTRUCTIONS, turn.prompt, turn.choices.size(), 3500)`。推理只需要这几个参数。不要发送存档、角色句柄、原始对话或玩家资料。提交返回 0 或任务失败时，调用 `Resolve(turn, nowMs, "", false)` 撤销本次建议。台词照常播放，不等待模型。
5. 后续帧用 `Poll` 取回复，按工作器实例和任务编号找到原角色与原请求。`Pending(turn, nowMs)` 为假时丢弃回复。提前到达的结果先保存在游戏侧，等角色进入这句台词再处理。将原始回复和当前许可传给 `Resolve`，只调用一次。在准备阶段调用会消耗请求且不播放动作。
6. 动作已经明显显示时调用一次 `Report(turn, nowMs, true)`。启动失败或动作还没显示就被打断时传 `false`。返回真说明本次回执已被接收。采纳后另有 2000 毫秒的回执窗口。没有回执、回复无效、游戏否决、中断或启动失败都不会增加习惯统计。通过许可且明确选择 0 的回复会记为一次主动静止。
7. 中断时调用 `Interrupt()`，由游戏停止动画并取消对应的后台任务。切换场景、剧情、台词段落、语气，暂停或结束说话也会撤销当前请求和回执。恢复时先提交新状态。读档时丢弃所有旧任务对应关系。

## 消息格式和限制

标记只用开发者定义的 ASCII 字母、数字、`_`、`.` 和 `-`。世界、存档和角色 ID 各 1 到 64 个字符。剧情标记、倾向和动作 ID 各 1 到 32 个字符。动作清单包含 1 到 8 个互不重复的 ID，倾向最多 8 个且不可重复。`none` 保留给静止。构造参数无效时，C# 抛出异常，Godot 实例保持禁用并导出空字符串。

`Prompt` 是第 1 版紧凑 JSON，最多 4096 字节。字段包含角色倾向 `traits`、当前候选 `choices`、近况 `recent`、习惯统计 `habits`，以及当前的 `scene`、`plot`、`beat` 和 `tone`。剧情推进时记得更换 `plot` 标记。下面的回复选择当前候选中的第一项。

```json
{"choice":1}
```

合法回复只能是 `{"choice":0}`，或者填入该请求候选表里从 1 开始的一位整数序号。标记之间允许 JSON 空白，回复最多 64 字节。额外字段、姿势数据、动作命令、解释文字、重复键、字符串和浮点数都会消耗本次请求且不产生动作。冷却可能改变下一次候选的排列，所以要按返回的 ID 映射。

每个角色只能有一个待答复的请求或一个待确认的动作。两次请求至少间隔 500 毫秒。两次决定之间至少间隔 1800 毫秒，主动静止也算一次决定。默认 18 秒内不会对同一场景、剧情和台词段落组合重复提问，也不会再提供刚播放过的动作。构造时传入 `allowRepeat: true` 可放宽这项限制，前两项最短间隔仍生效。

## 查看记忆与读写存档

`MemorySummary()` 可以查看模型收到的最近六件事和各动作的统计。`count` 表示实际播放或主动静止次数。每条记录给 `weight` 贡献 `floor(3600000000 / (3600000 + ageMs))`，初始为 1000，一小时后为 500。按游戏提供的时钟，七天后过期。最多分别保留 16 条观察和 16 条决定，密集的观察事件不会挤掉动作冷却记录。

切换场景保留记忆。存档前先用当前时钟刷新 `Update`，再把 `ExportMemory()` 写入该角色的存档记录。格式为最多 8192 字节的 ASCII 文本，以 LF 换行，最早的记录在前，末尾没有换行。

```text
GCM1|school|slot3|tutor
observed|1500|classroom|proof_ready|explain_key_point|firm|pupil_confused
played|0|classroom|proof_ready|explain_key_point|firm|index_raise
```

每行依次记录类型、距今毫秒数、场景、剧情、台词段落、语气和标记。`none` 行的 ID 也是 `none`。使用游戏现有的存档完整性机制原样保存这些字节。快照包含世界、存档和角色标识，不能把它发给模型。

读档后先调用 `ImportMemory(snapshot, nowMs)`，再提交新状态。记录年龄会按新时钟重新计算，离线时间不计入。即使读入同一份快照，旧请求也会失效。归属不符、版本不符、数据损坏或清单已移除历史动作时，整份快照被拒绝。原记忆仍可查看，建议功能会停用，直到成功导入或明确调用 `ClearMemory(nowMs)`。时钟倒退采用相同处理。换世界、存档或角色时新建实例。

## 离线验证

在本目录运行 `python check.py`，至少指定一个参数。`--engine <Godot 控制台程序>` 对应 Godot 4.8，`--editor <Unity 的 Editor 目录或 Unity.exe>` 使用 Unity 2022.3 随附的 Roslyn 和 Mono，`--dotnet <dotnet 程序>` 使用 .NET SDK 10 构建 C# 8 的 .NET Standard 2.1 类库。测试会回放相同的调用，对照独立预期并比较各环境输出，不会启动 Unity 编辑器或语言模型。可用 `--scratch <目录>` 放临时文件，用 `--out <新文件>` 保存 JSON 报告。
