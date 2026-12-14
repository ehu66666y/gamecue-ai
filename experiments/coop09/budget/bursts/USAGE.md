# One dirty view per actor

[Measurements](README.md) · [中文结果](README.zh-CN.md)

Use [BurstBudget.cs](BurstBudget.cs) or [burst_budget.gd](burst_budget.gd) when a single fresh look can cover **all** pending changes for one actor. This policy uses a fixed relative deadline and one unit per complete view. For independent scopes or variable costs, use [ObservationBudget](../README.md).

In a C# method with `using LSM.GameAI.Cooperation;` in the file, try

```csharp
var b = new BurstBudget(1, 256, 8, 43, 6); // epoch, actors, target, ceiling, horizon
for (int a = 1; a <= 256; ++a)
{
    b.Bind(1, a, 1, 0);
    if (b.Offer(1, a, 1, 0, 7, 0, 6) != "queued") throw new System.InvalidOperationException();
}
for (int t = 0; t < 6; ++t)
{
    var report = b.Step(t, job => System.Console.WriteLine(job.Actor));
    System.Console.WriteLine(report.Dispatched);
}
```

The Godot 4.8 equivalent uses the same positional arguments.

```gdscript
const Burst := preload("res://burst_budget.gd")

func example() -> void:
	var b := Burst.new(1, 256, 8, 43, 6)
	for a in range(1, 257):
		b.bind(1, a, 1, 0)
		if b.offer(1, a, 1, 0, 7, 0, 6) != "queued":
			push_error("Unexpected admission failure")
			return
	for t in 6:
		var report := b.step(t, func(job): print(job.actor))
		print(report.dispatched)
```

Both examples dispatch 43, 43, 43, 43, 42 and 42 actors in successive ticks. The prints only teach the schedule. In an actual game, recalculate the actor's whole authorized view synchronously. Recheck permission and the complete set of competitors before arbitration. The queue never holds an object ID, model output or authority.

* Use positive epochs and generations, nonnegative revisions and ticks, and actor slots 1 through N. Actors, target, ceiling and horizon are each between 1 and 4,096. The target cannot exceed the ceiling. Invalid configuration throws in C# or leaves Godot `epoch == 0`.
* Bind a context before offering work. Use one nonnegative 32-bit scope per revision for the actor's whole view. Room changes require a newer revision. Conflicting scopes stop that context and return `scope`. A stop records the latest generation and revision even if the corresponding bind is late. Resume only with a newer revision or generation. Reset to a higher epoch on reload and rebind every actor.
* Call `Offer(epoch, actor, generation, revision, scope, now, now + horizon, 1, urgent)` **before** the current tick's Step. The first offer returns `queued`. A duplicate returns `coalesced` and preserves the original deadline. Only urgency can rise. A late offer for a closed tick returns `closed`. Wrong horizons return `window`. Handle `expired`, `invalid`, `stale` and `busy` explicitly. Never retry an old observation as fresh.
* Invalidate live tickets and perform manual stops immediately in the host. `Stop`, `Bind` and `Reset` take effect even inside a callback. A recursive step or offer returns `busy`. Never yield or run inference in a callback.
* Run one step per increasing simulation tick. `RequiredUnits` is the minimum constant rate needed for the pending deadline prefixes. `Overloaded` reports when that rate exceeds `Ceiling`. `Planned` is the pending count capped by `min(Ceiling, max(Target, RequiredUnits))`. `Dispatched` counts actual attempts. Expiry cleanup and planning inspect O(pending actors) entries inside the tick. The ceiling limits complete looks, without imposing a wall-clock limit.

## 中文接入说明

当一次完整观察能覆盖该角色的所有变化时，使用这个方案。上面两个例子在连续六帧分别派出 43、43、43、43、42、42 次观察。实际接入时，把打印换成宿主同步重查完整视图。裁定前再次核验权限和所有竞争者。不同范围要分别处理，或单次费用差异较大时，使用[普通调度器](../README.zh-CN.md)。

* 构造参数依次为世界代次、角色数、常规目标、单帧上限和时限。后四项各限 1 至 4,096，目标不得高于上限。配置错误时 C# 抛异常，Godot 保持 `epoch == 0`。世界和角色代次为正，修订号、帧号非负。角色编号从 1 开始。
* 先绑定，再按示例提交。每个修订号对应一个完整视图的非负 32 位范围编号。切换房间先提高修订号。范围冲突返回 `scope` 并停用该版本。停止时记录最新代次和修订号，迟到的绑定无法恢复旧请求。恢复时提高修订号或角色代次。读档后提高世界代次，重置并重新绑定所有角色。
* 必须在当前帧调度前提交，截止帧等于当前帧加固定时限。首次入队返回 `queued`，重复提交返回 `coalesced`，只提升紧急程度，不推迟截止帧。已调度的帧返回 `closed`，时限错误返回 `window`。对 `expired`、`invalid`、`stale` 和 `busy` 分别处理，不能把旧观察当成新结果重试。
* 手动停止和作废凭证由宿主立即处理。回调内停止、重绑、重置同样立即生效。嵌套调度或入队返回 `busy`。回调内不等待异步操作，不运行推理。
* 每帧调用一次，帧号严格递增。`required_units` 是当前待办在各个截止时间前完成所需的最低恒定速率。速率超过上限时 `overloaded` 为真。`planned` 受待办数和上限共同限制，`dispatched` 记录实际派出的次数。清理和规划按待处理角色数线性扫描，计入本帧耗时。单帧上限限制完整观察次数，无法硬性限制毫秒数。
