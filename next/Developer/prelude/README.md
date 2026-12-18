# Optional loading-screen prelude · 可选加载期预热

Add **one** helper beside the SDK. Choose one method and finish it before enabling input. It uses only the loaded speech model, a private reader and a private ledger for 15 invented lines. It never confirms or applies actions. You can abandon a sliced job between steps.

在 SDK 旁新增对应脚本。模型载入后任选一种方式运行一次，完成后再开放输入。助手只共享已加载的模型，用独立读取器和账本预览 15 句虚构指令，不确认、不执行，分步任务可随时丢弃。

### .NET 10 / Unity 2022.3

Copy [ReaderPrelude.cs](ReaderPrelude.cs) into the game assembly referencing `LSM.GameAI`. 将脚本放入引用 `LSM.GameAI` 的游戏程序集，文件顶部引入 `using LSM.GameAI.Cooperation;`。

```csharp
// In an async loader on a threaded host · 有线程池时在异步加载函数内使用
await ReaderPrelude.RunAsync(model);
```

An optional second argument accepts a CancellationToken checked between lines. Keep Unity objects on the game thread. 可传入第二个参数 CancellationToken，在句间取消。Unity 对象留在主线程，切勿同步阻塞等待后台任务。

```csharp
// Or during a blocking load · 或在阻塞加载时一次完成
ReaderPrelude.Run(model);
```

```csharp
// Alternatively, inside a Unity IEnumerator coroutine · 或在 Unity 协程内分帧
var work = new ReaderPrelude(model);
while (work.Step()) yield return null;
```

### Godot 4.8

Copy [reader_prelude.gd](reader_prelude.gd) to `res://`. 将脚本放在项目根目录，在场景节点的加载函数内调用。

```gdscript
var work := preload("res://reader_prelude.gd").new(model)
while work.step():
    await get_tree().process_frame
# One shot instead of the loop · 一次完成时将循环换成 work.run()
```

A step reads one line. The first call can still exceed a frame. Record cold first use, loading time and post-load latency separately. 逐句分帧没有硬性时限，首步仍可能超出一帧。分别记录冷启动首句、预热耗时和预热后延迟。

[Measurements and reproduction · 实测与复算](RESULTS.md)
