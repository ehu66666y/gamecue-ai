# 这个角色现在会做招牌动作吗？

[English](README.md)

老师讲到关键处，可能抬起食指，也可能只点点头。游戏决定哪些姿态可用。后台剧情模型结合当下剧情、语气、近期经历和匹配的每周记录，判断是否适合做动作。模型随时可以选择静止。通过后，本地小模型 GesturePlayer 控制动作的轻重、起落和停顿。

这是可选接入。C# 将 `runtime/GestureDirection.cs` 放入 `CSharp/Runtime`，与 LocalStoryWire 在同一程序集编译。Godot 将 `runtime/gesture_direction.gd` 放入 `Godot/addons/gamecue_reader`。套件已提供 GestureRecollection、StoryAdvisor、LocalStoryWire、StoryWorker、GesturePlayer 和 GestureWeights。游戏自行把动作 ID 映射到角色身上的姿态或动画片段。原有项目可继续按原接口运行。

## 两种提问方式

* 不传分数时，模型可从所有当前合规的动作中选择一个，或保持静止。助手按 ASCII 字符顺序排列候选、近期习惯统计和对应的每周权重，保留静止项本来的位置和近期事件的时间顺序。
* 传入 0 到 1000 的整数分数时，只询问当前可用且得分最高的一个动作。并列时选 ID 按 ASCII 排序最靠前的动作。未评分和零分都排除。出现未登记的 ID、越界分数或没有合格的正分动作时跳过。模型拒绝后，本轮结束。

分数可以来自角色手部是否空闲、台词重音或游戏自己的打分模型。套件内的 GesturePlayer 负责动作曲线，动作 ID 的偏好由游戏提供。分数、原始台词、角色名和存档名留在游戏端。助手只发送原始剧情指令和许可的 v1 字段，收到答复后先映射回原票据下标，再由顾问判定能否采纳。

## C# 8 和 Unity

```csharp
using System.Collections.Generic;
using LSM.GameAI;

public sealed class Tutor
{
    public readonly GestureDirection Cues = new GestureDirection(
        "school", "slot3", "tutor", new[] { "small_nod", "index_raise" },
        new[] { "explain/firm", "greet/warm" });

    public StoryAdvisor.Ticket Prepare(StoryWorker readyWorker, long now,
        GestureDirection.Frame frame, bool handFree, int stress)
    {
        var scores = new Dictionary<string, int> {
            ["index_raise"] = handFree ? stress : 0, ["small_nod"] = 500
        };
        return Cues.Begin(readyWorker, now, frame, scores);
    }

    public float Sample(StoryAdvisor.Ticket line, long now, GestureDirection.Frame frame) =>
        Cues.Tick(line, now, frame, .8f, .4f, .1f, .6f, .7f);

    public bool OnVisible(StoryAdvisor.Ticket line, long now, GestureDirection.Frame frame) =>
        Cues.ConfirmVisible(line, now, frame);
}
```

## Godot 4

```gdscript
extends RefCounted

const Direction := preload("res://addons/gamecue_reader/gesture_direction.gd")
var cues := Direction.new("school", "slot3", "tutor", ["small_nod", "index_raise"],
    ["explain/firm", "greet/warm"])


func prepare(ready_worker, now: int, frame, hand_free: bool, stress: int):
    var scores := {"index_raise":stress if hand_free else 0, "small_nod":500}
    return cues.begin(ready_worker, now, frame, scores)


func sample_pose(line, now: int, frame) -> float:
    return cues.tick(line, now, frame, 0.8, 0.4, 0.1, 0.6, 0.7)


func on_visible(line, now: int, frame) -> bool:
    return cues.confirm_visible(line, now, frame)
```

## 跑完一句台词

1. 每个世界、存档和角色组合各建一个实例。启动可信的 StoryWorker，也可以接入已有的 LocalStory 提供方。游戏逐帧检查线程是否就绪。Begin 会替换该角色的上句台词，最多提交一次，返回空票据就跳过。工作线程再次就绪后可给其他角色复用。任务期间只让助手轮询和取消对应工作。退出时先对角色调用 Interrupt，再关闭线程。
2. 每帧构造最新的 `new GestureDirection.Frame(speaker, scene, plot, beat, tone, revision, allowed, speaking)` 或 `Direction.Frame.new(...)`。同一句台词保持相同的非负版本号 revision。换句、更换骨骼或姿态可用性发生改变时更新版本号。allowed 需要包含暂停、当前发言权和游戏的装饰动作许可。准备说话时 speaking 为 false。Begin 在分数后还可接有效期和一个观察标记，有效期为 1 到 15000 毫秒，默认 3500 毫秒。
3. 回调时使用原票据。用单调递增的毫秒时钟逐帧 Tick，预取时也要调用。提前到达的回复会等到角色真正说话。换场、撤销许可、停止讲话或超时都会撤销在途工作。End(line) 只结束对应台词，Interrupt 终止角色当前的工作。票据上的展示字段无需再次提交。
4. Tick 后五个动作参数依次是重音、语速、疲劳、熟悉度和精力，范围均为 0 到 1。之后可传入重复次数 1 到 3 和 witnessedStill。每帧按 Gesture 选择姿态，用返回值替换叠加权重，零也要写回。ID 改变时清除上一个姿态。只有这一帧在画面中真的显示了动作，才用同一票据、时间和帧调用 ConfirmVisible。首次可见回执需在台词过期前且采纳后 2000 毫秒内到达。单凭启动成功或采样权重大于零不会写入已播放记录。确认后允许姿态自然收尾。
5. 合法的静止决定会进入近期记录。只有游戏确认发言帧确实静止，才传 witnessedStill，让本周也记一次。否决和超时不计。原有冷却继续生效。
6. 在当前帧更新后同时保存 ExportMemory 和 ExportTrends。角色空闲时，存档前可先调用 AdvanceIdle(now) 更新时间。ImportMemory(memory, trends, now) 沿用 GCM1 和 GCR1 格式。请保留旧存档中的动作表和登记组合顺序。载入会撤销在途工作。加载失败或时钟回退后，须重新成功加载或调用 ClearMemory。Godot 对应方法名用小写加下划线。

## 复测动作导演

在构建或解压后含有 `direction` 和 `DevKit` 的开发包目录运行。下面的 PowerShell 示例使用 Python 3.11 以上版本和 .NET 10 SDK，提供方返回模拟答复。游戏运行时无需 Python。

```powershell
python -X utf8 -I -B -S direction/check.py --kit DevKit --scratch $env:TEMP --dotnet (Get-Command dotnet).Source
```

要同时验证 Godot 4.8 和 Unity 2022.3，加上 `--engine $godot --editor $unityEditor`，分别指定控制台程序和 `Unity.exe` 的路径。要比较 CPU 模型的结果，加上 `--worker $gameCueStory --out $freshJson`，分别指定配套 Windows x64 完整试玩包中的原版 `GameCueStory` 目录和新的报告路径。脚本核验程序、清单和模型文件后，通过本地管道提问。

## 实测与局限

Godot 4.8、.NET SDK 10.0.303 和 Unity 2022.3.62f2c1 Roslyn/Mono 各通过 119 组用例和两角色共用工作线程测试。三端送出的提示、动作选择和两份存档一致。自定义提供方直接返回单词 timeout 时，Godot 显示 late，C# 显示 invalid，两边均丢弃答复。另测了实际取消和墙钟过期。未运行 Unity 编辑器场景、独立游戏包或角色骨骼渲染。

同一个 Qwen2.5-0.5B-Instruct Q4_K_M CPU 进程处理公开的 12 条包裹剧情。每种方式按原动作表和反向动作表各测一次。每行耗时是 24 次本地管道往返的中位数。

| 方式 | 原序命中 | 逆序命中 | 结论改变 | 中位毫秒 |
| --- | ---: | ---: | ---: | ---: |
| 原始顾问 | 6 | 8 | 5 | 159.93 |
| 规范排序 | 6 | 6 | 0 | 207.28 |
| 宿主只提议一个动作 | 9 | 9 | 0 | 147.04 |

最后一行使用示例规则。强调类语气的重音分为 800，其余为 250。抬指和点头的对应分数为 800 和 250，越接近就越优先。模型仍漏掉了第一条线索与提醒细节时的抬指，在重复讲解时又抬了一次手。这是公开开发样例，无法推算新剧情的准确率或保证提速。

另外做了 16 次近期记忆为空的合成对照。双动作角色 8 次都静止。套件的两个商店单动作场景在无记录时都选抬指，前一周抬指 24 次时都选静止。前一周静止 24 次时只在讲解场景保持静止，静止和抬指各 12 次时只在发现线索场景保持静止。这些对照说明部分情境会受较早记忆影响。全程只使用合成经历。
