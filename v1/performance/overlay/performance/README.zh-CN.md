# 阿翎这句话要抬手吗？

[English](README.md) · [Godot 4.8](runtime/gesture_performance.gd) · [Unity / C# 8](runtime/GesturePerformance.cs) · [剧情、见闻与语气](delivery/README.zh-CN.md)

客人只摇了两下银铃，阿翎却听见了第三声。她可以抬起食指，示意客人再听一次。若右手正忙，游戏会在询问模型前排除抬指。说到一半右手被占用，正在播放的姿势立即归零，台词继续。

**第一步建议直接试本地习惯模式。** 它使用已有的习惯评分器和动作小模型，不需要后台线程或模型服务。需要剧情模型多把一道关时，切到审核模式。下方实测中，审核减少了不合时宜的抬手，也漏掉了几次适合强调的动作。

## 玩《第三声铃》

在开发包的 `Developer` 目录运行。需要 Python 3.11+ 标准库，把 `$godot` 设成 Godot 4.8 控制台程序的路径。目标目录必须是新目录。脚本读取同包的示例并生成独立副本，原示例和存档不变。

```powershell
$project = Join-Path $env:TEMP "Chime-Performance"
python -X utf8 -I -B -S performance/sample/build.py --engine godot --out $project
& $godot --path $project
```

* 按 **1**，等她说到重音，观察右手和动作手记。按 **H** 占用右手，再按 **1**。这次没有抬指，台词照常播放。按 **4** 看点头。按 **H** 松开右手。若想验证中途取消，等上一句结束后按 **1**，在重音前再按 **H**。
* **空格** 逐句前进，**Esc** 打断，**M** 切换中英文。**S** 保存当前台词和记忆，**L** 读档，**R** 只清空本轮，保留磁盘存档。每次生成的工程都有独立存档目录，导出时请包含 `samples/studio.gch`。
* Windows x64 有原版可信 `GameCueStory` 时，设置 `$story` 为它的完整目录，再运行 `& $godot --path $project -- "--story=$story"`。等右页显示模型就绪。示例固定了对应版本的程序摘要，模型未就绪、繁忙、超时或格式错误都会跳过动作。不会临时切到本地模式，也不会代为下载安装。

## 接入 Unity 2022.3

```powershell
$sample = Join-Path $env:TEMP "Ferry-Performance"
python -X utf8 -I -B -S performance/sample/build.py --engine unity --out $sample
```

生成目录含独立运行时代码、`GameCueFerry.cs`、`FerryMotion.cs` 和 `studio.txt`，使用 C# 8、.NET Standard 2.1。新工程复制到 `Assets/Ferry`。已有 SDK 或旧渡船示例时，先核对同名文件，避免重复编译。把 `Runtime` 中新增类与 `LocalStoryWire` 放进同一程序集。

在角色的 SkinnedMeshRenderer 上添加 **GameCue → Ferry gestures**，指定游戏相机和 Profile。Humanoid 可自动找到头部和右食指近节，其他骨架手动指定两个关节。按绑定姿势调整局部旋转轴及角度。播放前勾选 **Local Only** 可直接试动作。审核模式把已就绪的 `StoryWorker` 传给 `Begin`。

```csharp
// ferry 是场景里的 GameCueFerry。先开始台词，revision 每句递增。
ferry.HandBusy = handBusy;
var frame = new LSM.GameAI.GestureDirection.Frame(ferry.Speaker, "pier",
    "moor", "explains_the_mooring_rule", "clear", revision, true, true);
var line = ferry.Begin(worker, frame,
    new GameCueSamples.FerryDelivery(.89f, .55f, .14f, .42f, .85f), 3750);
```

手部状态变化时立即更新 `ferry.HandBusy`。对话状态变化时传 `ferry.UpdateLine(line, newFrame)`。组件在 LateUpdate 叠加姿势。游戏渲染回调确认指定关节确实贡献给游戏镜头时，才传 `ferry.ConfirmVisible(line, renderedFrame, camera)`，票据与帧号使用提交该次绘制时保留的值。遮挡、不可见和未绘制都不要确认。台词结束调用 `ferry.EndLine(line)`，切场景时 `ferry.Interrupt()`。

## 直接接入任意角色

每个世界、存档槽、角色各持有一个 `GesturePerformance`，在游戏主线程使用。脚本生成的运行时已包含依赖。构造顺序与 `GestureRetention` 一致，末尾增加可选 `Settings`。运行时默认请求后台审核，示例《第三声铃》显式选择本地模式。

```gdscript
const Acting := preload("res://addons/gamecue_reader/gesture_performance.gd")
var policy := Acting.Settings.new()
policy.local_only = true
policy.seed = 29
var actor := Acting.new("canal", "slot3", "ling", ["index_raise", "small_nod"],
    ["explain/emphatic"], profile_text, true, ["expressive"], policy)
var frame := Acting.Frame.new("ling", "shop", "lost_property",
    "explain", "emphatic", revision, true, false)
var priority := {"index_raise": 0 if hand_busy else 900, "small_nod": 700}
var line := actor.begin(worker, now_ms, frame, priority, 3750, "three_rings")
```

1. 台词、基础动画立即开始。每句只调用一次 `Begin`，用新的递增版本号。最后一个布尔值 `speaking=false` 可以提前询问，到重音时改为 true。每句至多一个候选，一次后台请求。空票据表示跳过。状态、候选、播放动作、权重和回执分别见 `Status / Candidate / Gesture / Weight / Played`。Godot 使用小写蛇形命名。
2. 每帧覆盖动画通道，包括零。例如 `actor.tick(line, now_ms, frame, pose_allowed, 0.89, 0.55, 0.14, 0.42, 0.85)`。按 `actor.candidate` 重新计算该姿势是否仍被许可。五项 0–1 输入依次为重音、语速、疲劳、熟悉度和活力。可另传 1–3 次脉冲和 `witnessed_still`。动作模型在脉冲开始时预测幅度、起落、停顿和弯曲，帧间只采样。
3. 实际可见的当帧调用 `actor.confirm_visible(line, now_ms, frame, pose_allowed)`。只接受首次正权重回执。只有在画面确认角色正在说话的当帧处理明确否决，才传 `witnessed_still=true` 记录静止。提议、超时和未显示的动作不会写入。场景、剧情、语气或权限变化立即中断。用 `end(line)` 或 `interrupt()` 收尾。
4. 审核模式由宿主预热和关闭 `StoryWorker`，同一工作器只处理一项请求。结果被领取后即可借给其他角色。只发送已许可的剧情标记、性格、候选、近期记录和同节拍同语气的每周权重。不要把台词原文、账号或私密数据写入标记。后台只能返回 0 或 1，不能修改剧情、存档或执行游戏操作。`ReviewChoice` 为 0 表示明确静止，1 表示同意，−1 表示没有有效审核结果，含纯本地模式。许可仍由游戏逐帧决定。

**重复回调。** 保留原始票据。旧版本、其他角色或同一版本重复调用 `Begin` 均返回空票据，不替换当前请求，也不推进时钟。同一版本下若撤销许可、移除候选动作、把其优先级设为零，或改变场景、剧情、节拍和语气中的任何一项，会立即中断动作。发声状态通过 `Tick` 更新，台词结束调用 `End`。

**共用后台。** 请一起升级 `GesturePerformance` 和 `StoryWorker`。角色用自己的请求编号调用 `PollJob` 和 `CancelJob`，Godot 中为 `poll_job` 和 `cancel_job`。即使宿主提前领取结果或取消请求，旧回调也无法取走或取消其他角色的新请求。无参数方法仍作用于当前任务。正常播放时请让角色自行领取和取消。

### 可调参数

| 参数 | 默认值 | 作用 |
|---|---:|---|
| LocalOnly | false | true 时完全跳过审核。构造时复制全部设置 |
| ReserveMs / MinimumMs | 650 / 120 | 从剩余台词中预留动作时间，余下不足最低时限就跳过。等待动作开始的时限最长为 15 秒 |
| CooldownMs | 0 | 0–60000，额外限制同一姿势。原有请求间隔 500 毫秒、决定间隔 1800 毫秒仍生效。默认还限制 18 秒内的重复，构造时传 allowRepeat=true 可放宽这项 |
| Strength / Soften | 1000 / 120 | 千分数。强度 1–1000。上次同姿势可见后最多衰减 0–1000，60 秒内线性恢复。默认最多减轻 12% |
| Seed / Model | 0 / null | 种子与台词版本共同决定可复现的细微变化。可替换内置 141 字节 GCG1 动作模型 |

`Begin` 的优先级表只接受 0–1000 的整数，缺项或零会禁用该动作。剩余时间之后可传观察标记、角色标签、补充词和自定义评分表。省略评分表时用 GCH1 和已显示历史评分。显式空表跳过动作。自定义评分有并列时先看优先级，再选更久未出现的姿势，仍并列就跳过。开发者可用 `habits/teach.py` 训练自己的偏好表。

动作开始前按模拟时钟计时，审核模式还会检查实际耗时。假设台词剩余 1000 毫秒，预留 650 毫秒，动作在第 340 毫秒启动，第 360 毫秒首次可见仍然有效。到第 350 毫秒才启动就已超时。首个可见回执须在台词结束前送达，而且自启动起经过的模拟时间须小于 2000 毫秒。未显示就被打断的动作不留回执。

### 持久化

模拟时钟按毫秒单调递增。回调后调用 `Capture(nowMs, checkpoint)`，活动台词使用最近采样的时刻，返回空串时保留旧档。游戏把文本和独立检查点编号一起原子保存。用 `Restore(snapshot, nowMs, checkpoint)` 恢复。读取失败、时钟倒退会停用该实例，重新读入有效存档或显式 `Clear(nowMs)` 才能恢复。

沿用 GCHS1，可与同一身份、动作顺序和节拍列表的 `GestureRetention` 互读。每种近期事件保留至多 16 条、最长一周。每周统计保留八个桶，权重从 8 降到 1。至多 64 条确认回执，八个模拟周过期。离线期间不推进。读档不续播，不重发请求。存档校验可发现损坏，防回滚和真实性由游戏负责。

## 实测与复现

[固定协议](tests/PROTOCOL.md) · [16 条情境](tests/cues.tsv) · [逐条结果](evidence/cpu-paired.txt) · [首次五句记录](evidence/chime-first.txt)

| 方案 | 静止 | 不宜抬指却抬了 | 适合抬指却没抬 | Begin 中位 / 最大 | 后台中位 / 最大 |
|---|---:|---:|---:|---:|---:|
| 本地习惯 | 3/16 | 6/8 | 1/8 | 95.5 / 141 微秒 | 无请求 |
| 增加 CPU 审核 | 13/16 | 0/8 | 5/8 | 347.5 / 486 微秒 | 216 / 253 毫秒 |

两种模式同有三句本地未提议。Qwen2.5-0.5B-Instruct Q4_K_M 对其余 13 句明确同意 3 次、否决 10 次。原演示五句另测，第二句没有提议，其余四句均收到 0。首次五句审核耗时 276–364 毫秒，复核为 345–518 毫秒。这里的标签代表作者偏好。数据来自一台 Windows 机器的无界面测试，未验证公开场景泛化、屏幕遮挡或 Unity 独立播放器。

```powershell
python -X utf8 -I -B -S performance/check.py --scratch $env:TEMP --engine $godot --editor $unityExe --dotnet (Get-Command dotnet).Source
```

三种宿主可任选，`$unityExe` 指 Unity 2022.3 的 Unity.exe。默认运行固定后台回调、真实习惯与动作模型、两端存档和示例检查。加 `--story $story` 与 `--engine` 一起使用，核对原版 Windows x64 程序及模型、库哈希后，另跑五句和固定 16 题。无界面检查用模拟渲染回执，16 题只采样权重。源树运行两个脚本时均可用 `--developer` 指定包含 DevKit、habits、direction 和 tendency 的开发包目录。
