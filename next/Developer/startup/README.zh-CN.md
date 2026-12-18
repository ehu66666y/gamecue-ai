# 在场景加载时准备读取器

[English](README.md)

加载画面需要持续刷新时，可选用这个 C# 助手。后台线程先构造并校验 `SpeechHead`，再用独立的读取器和账本预读 15 句虚构指令。游戏只接收准备好的模型，无需重复调用预热脚本。

## Unity 2022.3 接入

1. 导入 `DevKit/CSharp/Runtime`、[ReaderPrelude.cs](../prelude/ReaderPrelude.cs)、[ReaderStartup.cs](ReaderStartup.cs) 和 [GameCueStartup.cs](GameCueStartup.cs)。把 `GameCueLab.bytes` 放在 `Resources` 目录，或在检查器中指定该资源。
2. 给场景物体添加 **GameCue → Reader Startup** 组件。它会在启用时开始加载，并在控制台报告就绪或错误。`Model` 为空时保持输入关闭，用 `Loading` 和 `Error` 查看状态。
3. 在主线程接入游戏。下例是控制器片段，使用 `DevKit/CSharp/Samples/LabelDesk.cs`，需引入 `GameCueSamples`、`LSM.GameAI.Cooperation` 和 `UnityEngine`，并将组件拖到 `startup` 字段。原版贴签柜台演示会自行加载模型。

```csharp
[SerializeField] GameCueStartup startup = null;
readonly LabelDesk desk = new LabelDesk();
SpeechHead bound;
CommandPort port;

void Update()
{
    var ready = startup.Model;
    if (ready == bound) return;
    port?.Stop();
    port = ready == null ? null : desk.Connect(ready);
    bound = ready;
}

CommandPort.View Preview(string line, long tick) =>
    startup.Model == bound ? port?.Ask(line, tick) : null;

void OnDisable() { port?.Stop(); port = null; bound = null; }
```

调用 `Reload()` 或 `Cancel()` 前先停止正在使用的指令端口。禁用组件、卸载场景都会取消加载。预览、确认和游戏操作都留在主线程同步执行。WebGL 播放器强制使用 **Blocking**。其他没有工作线程的平台也应勾选它，并安排在允许阻塞的加载阶段。

## 在其他 C# 宿主中使用

运行库之外只需两个读取器助手。创建一个 `ReaderStartup`，调用 `Begin(ownedBytes)` 后交出数组所有权，即便取消也不要改写数组。每帧在同一线程调用一次 `TryTake(out var model, out var error)`。返回 true 时取走一次模型或异常。`Cancel()` 和新的 `Begin` 会立即丢弃旧请求，正在进行的构造或当前一句仍可能执行完。同步加载使用 `Begin(ownedBytes, blocking: true)`。

## 实测开销

Windows，单位为毫秒。每行取三个独立冷启动进程的中位数。**就绪**包含调用和轮询耗时，**总计**还包含接入柜台、首次预览“Label the spool.”的耗时。直接加载只构造模型，跳过预热。

| 宿主 | 路径 | 调用返回 | 就绪 | 首次 Ask | 总计 |
|---|---|---:|---:|---:|---:|
| .NET 10 | 直接 | 10.00 | 10.01 | 145.78 | 162.97 |
| .NET 10 | 后台 | 1.57 | 203.00 | 0.66 | 204.49 |
| .NET 10 | 阻塞 | 195.97 | 196.51 | 0.50 | 197.20 |
| Unity Mono | 直接 | 15.81 | 15.82 | 85.72 | 197.59 |
| Unity Mono | 后台 | 1.39 | 195.66 | 0.47 | 196.73 |
| Unity Mono | 阻塞 | 208.42 | 208.58 | 0.41 | 209.28 |

计时从字节已在内存时开始。Unity 查找资源、复制字节仍占用主线程。控制台每次未取到结果后请求休眠 1 毫秒，实际间隔受系统调度影响。后台模式单次轮询最长为 .NET 0.129 毫秒、Mono 0.038 毫秒。预热可能增加总耗时。

[原始计时与检查结果](results.json) · [验证脚本](check.py)。在 Windows 上使用 Python 3.10+、.NET 10 SDK 和 Unity 2022.3.62f2c1，在本目录运行 `python check.py --out local.json`。可用 `--kit` 和 `--editor` 指定路径。取消、重入、旧任务成功或失败后迟到的测试用独立副本插入暂停点，计时使用原助手。桌面和 WebGL 分支仅做了编译检查，未测编辑器运行模式、IL2CPP 或帧率。
