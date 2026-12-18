# 把角色习惯存进游戏存档

[English](README.md)

将 [GestureRetention](runtime)、[GestureHabits](../runtime) 和 [GestureDirection](../../direction/runtime) 的对应脚本一起放入开发包的运行时目录。每个世界、存档槽和角色组合在游戏主线程上创建一个实例。它管理评分器和导演，使用内置动作播放器。评分器没有提议时，本句直接跳过。

```csharp
var cues = new GestureRetention("fen", "leaf", "keeper",
    new[] { "nod", "flash" }, new[] { "grant/soft" }, profileText);
if (!cues.Ready || (loading && !cues.Restore(savedText, nowMs, saveRevision))) return;
var line = cues.Begin(worker, nowMs, frame);
```

```gdscript
var cues := preload("res://addons/gamecue_reader/gesture_retention.gd").new(
    "fen", "leaf", "keeper", ["nod", "flash"], ["grant/soft"], profile_text)
if not cues.is_ready() or (loading and not cues.restore(saved_text, now_ms, save_revision)):
    return
var line := cues.begin(worker, now_ms, frame)
```

使用与动作清单匹配的 [GCH1 配置](../README.zh-CN.md)。构造时还可传入 `allowRepeat` 和 `traits`。Begin 的可选参数依次为角色标签、附加词、时限和观察标记。在同一实例上沿用[导演回调](../../direction/README.zh-CN.md)。每帧 Tick 并覆盖动作权重，包括零。动作确实出现在画面中，才按当帧时间调用 ConfirmVisible。结束时调用 End，退出前调用 Interrupt。`Played` 返回副本。模型选择静止会进入近期记忆，只有游戏在处理回复的说话帧明确见证静止，才会把 `none` 加入 Played。超时或未显示的动作都不加回执。

本地评分没有选出动作时，状态为 `no_candidate`。角色会打断前一条提议并保留有效观察，不占用后台请求的冷却时间。100 毫秒后来了另一句台词，仍可发起第一次请求。真正发出过请求时，原有冷却规则照常生效。

## 保存与恢复

* 回调后调用 `cues.Capture(nowMs, saveRevision)` 或 `cues.capture(now_ms, save_revision)`。台词期间使用最后一次 Tick 的时间，空闲时可直接推进时间。**返回空串时保留原档。** 游戏存档层将文本和独立版本号一起原子保存。每个检查点使用不同版本号，读档时从外层存档传入预期版本。
* 时间和版本号均为 [0, 2⁵³−1] 内的整数。使用单调递增的模拟毫秒。没有现成时钟时，累计游戏未暂停时的模拟时间。读档会按新时钟重建时龄，离线期间不计时。最多保留最近 64 条确认回执，每条满八个模拟周过期。GCM1 近期事件和 GCR1 每周统计沿用各自的保留规则。
* 读档时，即使两次决定跨过一周或 16 次决定的保留边界，也要相隔至少 1800 毫秒。近期回执若对应已登记的情境，GCR1 必须在相应周次、节拍和语气下记有该动作。更早的回执不含情境，每条最多只能对应同一周、同一动作的一次统计。回执满 64 条后，周统计可能还保留着已被挤出的记录。反过来，某周的统计也可能比对应回执先过期。
* 读档即取消在途请求。读档失败或时钟倒退会暂停该实例，直到重新载入有效存档或明确调用 `Clear(nowMs)` 或 `clear(now_ms)`。读档不会续播动作或重放请求。
* GCHS1 包含版本号、有序动作清单、原样 GCM1 和可选 GCR1 文本、带时龄的回执与 SHA-256 校验值。保持 ASCII、LF 换行、身份和动作及情境顺序不变，最大 16 KiB。评分配置单独保管。旧版独立记忆流缺少完整回执，不能直接恢复。校验值用于发现损坏，验真和防回滚由游戏负责。

## 复测存档和读档

在构建或解压后含有 `habits` 和 `DevKit` 的开发包目录运行。下面的 PowerShell 示例使用 Python 3.11 以上版本和 .NET 10 SDK。

```powershell
python -X utf8 -I -B -S habits/retention/check.py --kit DevKit --scratch $env:TEMP --dotnet (Get-Command dotnet).Source
```

还可用 `--engine $godotConsole` 指定 Godot 4.8 控制台程序，用 `--editor $unityEditor` 指定 Unity 2022.3 的 `Unity.exe`。可单独选用，也可与 `--dotnet` 组合。

模拟提供方只接受唯一提议或返回零。允许导演重复动作时，同一句首次选择 `nod`，确认显示并重载后改选 `flash`。每个宿主核对原有的 6 份精确快照和 40 份异常存档。另有 13 份合法边界存档须原样读回，13 份校验值正确但记录互相矛盾的存档须拒绝。测试使用合成数据，没有渲染画面或调用真实模型提供方。
