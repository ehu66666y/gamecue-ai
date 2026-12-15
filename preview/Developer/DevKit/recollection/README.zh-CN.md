# 上几节课，老师是怎么强调重点的？

[English](README.md)

`GestureRecollection` 可以把过去几周真正看见的动作和静止表现交给后台语言模型。比如老师讲解时常抬起食指，这一次是否合适，还要结合眼前的剧情和语气。模型只能建议一个装饰动作或保持静止。游戏掌握许可、冷却、姿态和中断权。

## 接入

C# 把 `runtime/GestureRecollection.cs` 和 `StoryAdvisor.cs` 放进 `CSharp/Runtime`。Godot 把 `runtime/gesture_recollection.gd` 与 `story_advisor.gd` 放进 `Godot/addons/gamecue_reader`。下面的例子还用了相应的 `StoryWorker` 文件。自备后台模型也可以接收相同的指令、提示和候选数量。

每个世界、存档和角色组合在游戏线程上各建一个实例。它内部已有一个顾问。开发者最多登记八组互不重复的 `beat/tone`，即剧情节拍与语气。每部分限 1–32 个 ASCII 字母、数字、`_`、`-` 或 `.`。同一组合可跨场景和剧情阶段积累，含义不同时请分配不同的节拍标记。传入空列表即可关闭长期记忆，提示逐字节保持原样。原有游戏也可以继续单独使用 `StoryAdvisor`。

### C# 8 和 Unity

```csharp
using LSM.GameAI;

public sealed class LessonCue
{
    public readonly GestureRecollection Actor = new GestureRecollection(
        "school", "slot3", "tutor", new[] { "index_raise", "small_nod" },
        new[] { "explain/firm", "greet/warm" });

    public int Queue(StoryWorker worker, StoryAdvisor.Ticket turn, long now)
    {
        string prompt = Actor.Prompt(turn, now);
        if (prompt.Length == 0) return 0;
        int job = worker.Submit(StoryAdvisor.Instructions, prompt, turn.Choices.Length, 3500);
        if (job == 0) Actor.Resolve(turn, now, "", false);
        return job;
    }

    public string Receive(StoryAdvisor.Ticket turn, int job, StoryWorker.Reply reply,
        long now, bool allowed, bool witnessedStill)
    {
        if (job <= 0 || reply == null || reply.Job != job || !Actor.Pending(turn, now)) return "";
        return Actor.Resolve(turn, now, reply.Wire, allowed && reply.Error == "", witnessedStill);
    }
}
```

### Godot 4.8

```gdscript
extends RefCounted

const Actor := preload("res://addons/gamecue_reader/gesture_recollection.gd")
const Worker := preload("res://addons/gamecue_reader/story_worker.gd")
var actor := Actor.new("school", "slot3", "tutor", ["index_raise", "small_nod"],
    ["explain/firm", "greet/warm"])


func queue(worker: Worker, turn, now: int) -> int:
    var prompt := actor.prompt(turn, now)
    if prompt.is_empty():
        return 0
    var job := worker.submit(Actor.Advisor.INSTRUCTIONS, prompt, turn.choices.size(), 3500)
    if job == 0:
        actor.resolve(turn, now, "", false)
    return job


func receive(turn, job: int, reply: Worker.Reply, now: int, allowed: bool, witnessed_still: bool) -> String:
    if job <= 0 or reply == null or reply.job != job or not actor.pending(turn, now):
        return ""
    return actor.resolve(turn, now, reply.wire, allowed and reply.error == "", witnessed_still)
```

## 跑完一次发言

1. 使用单调递增的毫秒时钟。当前帧调用 `Actor.Update(now, "classroom", "proof_ready", "explain", "firm")` 或 `actor.update(...)`。状态变化、采纳答复和回报可见性之前都要刷新。需要记录角色获知的剧情标记时，在申请票据前调用 `Observe`。
2. 工作线程就绪后用 `turn = Actor.Request(now)` 申请票据。空票据直接跳过。有票据则提交一次，把工作线程实例、正数任务号、角色和原票据保存在一起。后续帧轮询结果。答复早到时，先留在游戏侧，等真正开始说这句台词再把匹配的答复交给 `Receive`。
3. 只有游戏在发言帧确认角色确实保持静止，才传 `witnessedStill = true`。计入长期记忆还需要当前许可和标准答复 `{"choice":0}`。短期顾问也能识别带空白的合法 JSON。没有回复、否决或超时都不会被长期记成静止。
4. 收到非空动作 ID 后，游戏可映射到预先制作的装饰姿态。采纳后 2000 毫秒内，用原票据调用一次 `Actor.Report(turn, now, visible)` 或 `actor.report(turn, now, visible)`。只有真正显示过的动作才会计数。单凭 `GesturePlayer.TryStart` 成功还无法确认可见。空 ID 不触发动作。
5. 中断时调用 `Interrupt`，取消对应的后台任务，丢弃映射并停止游戏侧姿态。退出时关闭工作线程。存档、脚本、原始台词和玩家资料不送入模型。

## 保留期限与存档

每个登记组合按周统计静止和各个动作。每项一字节，累计到 255 后封顶，最多保存 576 个计数。当前周每次计 8 分，向前每周递减 1 分，第八个周界到来时清除。单条经历可保留约 49–56 天游戏提供的时间。近期回执也可能出现在原有七天短期记忆中，两者有重叠。

`Prompt(turn, now)` 对失效票据返回空串。当前票据有效时，才可能追加一个字段，例如 `"weeks_same_beat_tone_weight":{"none":7,"index_raise":21,"small_nod":0}`。它只列静止和当前可选动作。如果没有匹配分数，或加入后将超过 4096 个 ASCII 字节，就沿用原提示。模型指令与返回格式不变。

将 `ExportMemory()` 和 `ExportTrends()` 一起写入同一份受保护的角色存档。加载时先调用 `ImportMemory(memory, trends, now)`，再提供新帧。Godot 对应 `export_memory`、`export_trends` 和 `import_memory`。加载会把周内进度接到新时钟上，离线时间不计。旧档首次升级时，可以将新实例尚为空的 `ExportTrends()` 作为第二个参数。

新增存档最多 4096 个 ASCII 字节，以 LF 分行。`GCR1` 头部绑定世界、存档、角色、有序动作表和有序登记组合。下一行保存本周经过的毫秒数，其后按序列出非空行。行号为“距今周数 × 组合数 + 组合下标”，随后依次记录静止和各个动作的次数。这里不保存场景日志或自由文本。导入格式错误或范围不匹配会撤销在途工作，旧的两份记忆仍可查看。导入被拒绝或时钟回退后，须重新成功加载或调用 `ClearMemory(now)`。格式正确的伪造计数仍可能改变分数，游戏需自行校验两份存档的完整性。

## 本地复验与实测结果

在本目录用 Python 3.11 以上版本运行，可选择一个或多个已有环境。下面的变量依次指向 Godot 控制台程序、Unity 可执行文件、临时目录和未占用的输出文件。加入 `--kit <根目录>` 可检查复制好的套件。只有要测可信的本机 Windows x64 模型时才加 `--worker <GameCueStory目录>`。工具默认核对本次已测程序的散列。自行构建时可用 `--expected-sha256` 指定可信构建的散列。

```powershell
python -B check.py --engine $godot --editor $unityExe --dotnet (Get-Command dotnet).Source --scratch $scratch --out $freshJson
```

[实测记录](results.json) 来自 Windows 上的套件副本。Godot 4.8、Unity 2022.3.62f2c1 的 Roslyn/Mono 和 .NET SDK 10 各执行 46,001 次操作，输出完全一致。C# 库使用 C# 8 和 .NET Standard 2.1。测试包括十二周的 12,000 次合成回执、时钟回退、取消、42 组异常存档及双历史满载。测得的最大提示为 3150 字节，新增存档为 3311 字节。未启动 Unity 编辑器界面，也没有测试独立游戏包或角色骨骼。

把三端核对过的合成提示通过本地管道送给一个 Qwen2.5-0.5B-Instruct Q4_K_M CPU 进程。每组都在游戏时钟第八天取样，原票据逐字节相同，七天短期记忆已清空。仅改变最初八分钟内 24 次合成回执形成的附加字段。0 表示静止，1 表示抬食指，2 表示点头，横线表示该组合未测。

| 开发场景 | 无附加字段 | 静止 24 次 | 抬指 24 次 | 点头 24 次 | 静止、抬指各 12 次 |
| --- | ---: | ---: | ---: | ---: | ---: |
| proof / arrival / doubt | 0 | 0 | 0 | 0 | – |
| shop_explain | 1 | 0 | 0 | – | 1 |
| shop_clue | 1 | 1 | 0 | – | 0 |

首批课堂证明、日常问候和学生疑惑三个双候选场景共 12 次都选了静止。之后沿用 stage 的两个商店开发对照，角色特征为善于表达，候选仅有抬食指。两个场景在反复抬指后均从 1 变为 0。静止历史和混合历史在两种剧情节拍下的影响不同。这 20 次开发对照说明小模型在部分情境下会响应旧经历，无法据此推算动作贴切度或通用准确率。
