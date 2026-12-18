# 在 Unity 里接入《灯下拾遗》的抬指动作

[English](README.md)

台词照常开口。后台本地模型根据剧情、性格和近期习惯判断**这句话要不要抬手指**。141 字节的 int8 小模型再根据五项说话状态决定**怎么抬、停多久、怎么放下**。组件只写角色身上的一个 Blend Shape 通道。

## 在自己的角色上试用

1. 使用 Windows x64 上的 Unity 2022.3。把开发包的 `CSharp/Runtime` 和 `CSharp/Samples/GameCueLantern.cs` 复制到 `Assets` 下。如果从源码接入，从各模块的 runtime 目录收集 `StoryAdvisor.cs`、`StoryWorker.cs`、`GestureRecollection.cs`、`LocalStory.cs`、`LocalStoryWire.cs`、`GesturePlayer.cs`、`GestureWeights.cs` 和 `LanternDirector.cs`，再加入 `sample/GameCueLantern.cs`。
2. 默认由[随包工作器](../stage/README.zh-CN.md)在 CPU 上运行 Qwen2.5-0.5B-Instruct。将可信、版本匹配的 `GameCueStory` 完整目录放在工程的 `Assets` 旁边。导出 Windows 游戏后放在游戏 exe 旁边。保留模型、依赖和许可证。组件会校验工作进程的 SHA-256。随包模式无需下载、开端口或安装 Python。工作进程缺失或校验失败时，角色保持原姿势。如需完全关闭后台建议，请在启用组件前取消勾选 **Background Advice**。
3. 找到挂有 `SkinnedMeshRenderer` 的同一个游戏对象，添加 **GameCue → Lantern Lane Finger**。在 **Shape Name** 填一个专用的 Blend Shape 名称，默认值是 `IndexRaise`。请用自己的角色提供这个形态，权重 100 表示食指完全抬起。Animator 不应给该通道写入曲线。示例不附带人物模型。
4. 首次启用前设好世界、存档槽、说话人和性格标签。在 Play Mode 打开组件菜单，先用 **Print gesture status** 查看状态，再选 **Read → Explain the bell**。到 Game 视图看手指，默认重音落在第 910 毫秒。用 **Stop gesture** 可立即打断。空白记忆下，**Welcome a visitor** 通常保持静止。重复抬指之间留足 18 秒游戏时间。

## 接对话回调

下面的脚本挂到接收对话事件的对象，在 Inspector 里指定手指组件。语音和字幕由原对话系统直接播放。每句台词结束时，请回传该句开始时拿到的编号。

```csharp
using GameCueSamples;
using LSM.GameAI;
using UnityEngine;

public sealed class ShopDialogue : MonoBehaviour
{
    [SerializeField] GameCueLantern finger = null;

    public int OnLineStarted(string speaker, string scene, string plot, string beat, string tone,
        string observation = null)
    {
        return finger.Speak(new LanternDirector.Beat(speaker, scene, plot, beat, tone,
            emphasis: .87f, pace: .40f, fatigue: .14f, familiarity: .68f, energy: .82f,
            durationMs: 4100, accentMs: 910, expiryMs: 2350, observation: observation));
    }

    public void OnLineEnded(int handle) => finger.EndLine(handle);
    public void OnSkip() => finger.Stop();
    public void OnCutscene(bool active) => finger.AllowGestures = !active;
}
```

切换台词时传入实际说话人。切换到其他角色会撤销上一句，编号 0 表示没有安排可选动作。只有角色确实感知到事件时才传入观察标记，例如 `bell_rang`。内置四句都省略了这项。世界、存档槽和角色 ID 各占 1–64 个 ASCII 字符。剧情标记和性格标签各占 1–32 个，只用字母、数字、下划线、句点和连字符。性格最多八项且互不重复。强调程度、语速、疲劳、熟悉度、精力均在 0 到 1 之间。时间满足 `0 ≤ accentMs < expiryMs ≤ durationMs`，过期时间最多 15000 毫秒。模型只接收标记和历史，避免在这些字段里写入对白正文和个人信息。

## 时钟、可见性和存档

- 从 `Start` 起在主线程调用。`LateUpdate` 每帧查看回复并按通道原值计算手势。其他动画接管、渲染器被禁用、换网格、暂停、失焦或撤销许可都会中断动作。只有同一通道仍保留组件上次写入的数值时才恢复原值。若菜单暂停对话但不改时间缩放，请设置 `AllowGestures = false`。恢复许可后须重新开始一句。
- 动作按缩放后的游戏时间计时，模型请求按实际经过的时间超时。早到的回复等到重音，过期仍未确认显示的抬指会被撤销，已确认的动作可以在本句内完成。游戏摄像机触发 `OnWillRenderObject` 时，只有权重比原值增加超过 2.4 个百分点才会记一次抬指。这个回调无法判断最终画面里手指有多少像素可见。若渲染管线另有可见性回调，可在本帧 `LateUpdate` 之后从该回调调用 `ConfirmVisible(handle)`。不要用定时器代替。没收到可见确认的动作不会写入抬指习惯。
- 模型明确选择静止时，组件先进入 `AwaitingStill`。只有游戏摄像机看见本帧正在讲话的角色、且专用通道保持原值，才记一次主动静止。自定义渲染管线可在此时调用 `ConfirmStill(handle)`。它只接受本句和当前采样帧。插话、过期、画面外和格式错误的回复不会在近期或每周记录中增加决定。游戏主动传入的观察事件（例如角色听到铃响）单独记忆。
- `Status` 可区分等待模型回复（`Waiting`）、等待重音（`Queued`）、已经抬指、主动静止、冷却拦截、未显示和异常。`RigReady`、`WorkerReady`、`QueuePosition`、`ReplyMs`、`Weight` 和 `Error` 可供调试。`ReplyMs` 不包含排队时间。

## 每位角色各存八周记录

Unity 示例默认勾选 **Remember Weekly**。[每周记忆](../recollection/README.zh-CN.md)与 Godot 场景使用同样的四组剧情节拍和语气。每次收到可见回执，当前周对应的次数才会增加。最近八周的权重从 8 递减到 1，时间按缩放后的游戏毫秒计算。轮到该角色派发任务时才生成摘要，只合计当前 `beat/tone` 且仍可选择的动作。队列里其他角色不会获得这份历史。

把 `finger.ExportMemory()` 返回的非空字符串原样放进该角色已有的受保护存档记录，下一句前在对应实例上调用 `finger.ImportMemory(saved)`。存读都会中断当前动作。校验失败、格式不符或作用域不匹配会暂停建议，直到成功读档或明确调用 `finger.ClearMemory()`。清除会同时重置近期历史、每周计数和待确认回执。游戏还需更新原存档中的记录，组件不会自行写文件或 PlayerPrefs。

开启周记忆时使用和 Godot 示例相同的 `L2` 封装，近期历史和每周计数合在一起计算 SHA-256。校验和可发现意外损坏，仍请沿用游戏的存档认证。旧的 `GCM1` 文本和 `L1` 封装可直接读取，周计数从空白开始。读档保留事件距今时长和周内进度。`MemorySummary()` 展示近期记录，`WeeklyReceipts` 显示上一次有效时钟下仍保留的每周回执总数。

需要关闭周记忆时，先保存、禁用组件、取消勾选 **Remember Weekly**，再启用并导入。示例会核对 `L2` 两部分，只保留近期历史，下一次写回 `GCM1`。切换世界、人物、存档槽或记忆开关后重新启用，会为新设置建立空白角色。各角色的存档请分开保存。

自行管理角色时，可用 `new LanternDirector(world, slot, speaker, traits, seed, LanternLines.Moments, rememberWeekly: true)`。两种回执都需要传入台词编号和当前帧的游戏时钟。其他场景可传入最多八个互不重复的 `beat/tone` 字符串，顺序固定。原五参数构造函数保留近期历史行为，获准的静止决定在重音时结算。新重载即使指定 `rememberWeekly: false` 也要求显式确认静止。

## 多个角色共用一个本地模型

默认情况下，绑定有效的组件共用一个本地模型进程。每位角色单独保存性格、存档历史、手势播放器和台词编号。推理只使用当前请求携带的剧情上下文。勾选 **Private Worker** 可让某位角色独占队列，随包模式下会额外启动进程并加载一份模型。工作器路径、校验值、本机端口、模型名或提供器不同的请求不能混用同一队列。

队列一次最多容纳八名角色，含正在推理的一名。`QueuePosition` 从 1 开始，离开推理队列后变为 0。同一角色换句会撤掉旧请求，新句排在队尾。队满时返回 `queue_full`，不会自动重试。轮到队首时还要检查当前表演许可。游戏时间和实际经过时间都限制请求寿命，等待期间也计时。过期请求直接丢弃，其他角色保持原来的先后次序。

禁用组件会立即中断该角色的动作。最后一人离场时由后台关闭工作进程。下一场景会等旧进程关闭后再启动共享模型。重新启用同一个组件会保留角色的内存记录。自行接入时，宿主可创建一个 `StoryQueue(directory, digest)`，把它传给各角色的 `SpeakQueued`，每帧在主线程调用每位活跃角色的 `Tick`。角色离场调用 `Stop`，全部离场后异步等待 `CloseAsync()`。已有的 `Speak` 接口仍可配合角色独占的 `StoryWorker` 使用。接入自定义模型时，请确保请求之间不保留角色上下文。

## 换成本机已有的更大模型

[本机兼容服务](../local_story/README.zh-CN.md)**必须由游戏代码明确开启**。先禁用手指组件，保持 **Background Advice** 勾选，给需要共用服务的各角色调用一次下方方法。所有角色使用同一可信端口和准确的模型名。该设置只保留在当前组件实例内。要换回随包工作器，请在组件禁用时调用 `UseBundledStory()`。

```csharp
using GameCueSamples;

public static class LocalCast
{
    public static bool Select(GameCueLantern finger, int port, string model)
    {
        if (!finger.UseLocalStory(port, model)) return false;
        finger.enabled = true;
        return true;
    }
}
```

返回 true 表示组件已接受配置。启用后查看 `Error` 和 `WorkerReady`。注册不会探测端口，只有通过检查的任务才会在后台向 `127.0.0.1:<端口>/v1/chat/completions` 发送固定指令和公开标记。客户端不会使用代理、凭据、跳转或工具调用。服务须原样回传模型名，使用 `Content-Length` 返回一条非流式助手答案，随后关闭连接。请检查服务本身的日志和请求转发设置。服务过慢或协议不匹配时，角色保持原姿势。可根据本机速度设置台词的有效期。

自行管理队列时，可让各角色共享 `new StoryQueue(port, model)`。独占工作器则调用 `LocalStory.Start(worker, port, model)`，再走 `Speak`。每个工作器只选一种启动方式，失败时不会自动切换提供器。

## 离线检查

在本目录使用 Python 3.10 以上版本和已安装的 Unity 工具链。将 `$editor` 指向 Editor 目录或 `Unity.exe`，将 `$worker` 指向匹配的可信工作进程目录。

```powershell
python -I -B -S check.py --editor $editor --worker $worker --out unity-audit
```

输出目录须尚未创建。省略 `--worker` 可只跑固定回复测试。`--kit` 可传入已组装的 DevKit 根目录或其中的 `CSharp` 目录。用 `--scratch <已有目录>` 指定临时目录的上级。检查脚本引用本机 UnityEngine 程序集编译，随后用 Unity Mono 运行控制台测试。游戏时钟和可见性确认由测试程序提供，全程不启动编辑器。

本次单角色 CPU 验证共六组，前四组从空白历史开始。后两组读入先前保存的记录，再推进 25 秒游戏时间，已超过重复保护期。上一句是“解释银铃”时，再说“解释银铃”仍抬手。上一句是“发现线索”时，同一句解释保持静止。另外用两个角色共用一个本地模型，验证了首句取消、回调编号互换和一人离场后另一人继续说话。结果适用于这组固定样例和对应模型，无法推算普遍准确率。

每周记忆检查覆盖排队时跨周、八周失效、存档错配、校验损坏、回执缺失、插话、关闭记忆和清除。使用随包 CPU 工作器实测，读取 `L2` 后推进七天游戏时间，再次抬指并收到第二次回执。本检查仅注册本机兼容服务，没有向服务提交任务。另有使用临时回环程序的[协议验收](../local_story/README.zh-CN.md)，未评估更大模型的实际效果。

**Play Mode 需单独验收。** 请在自己的角色上检查非零初始权重、动作打断、其他动画接管、画面外发言、时间缩放暂停和禁用再启用。确认原姿势或新动画的数值保留，只有实际可见的动作才增加抬指记录。控制台检查不覆盖 Unity 画面和 IL2CPP 构建。
