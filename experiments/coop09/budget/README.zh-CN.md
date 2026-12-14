# 为重新观察分配每帧预算

[English](README.md) · [负载实验](study/README.zh-CN.md) · [处理集中变化](bursts/README.zh-CN.md)

这个教学例子让两个伙伴共用每帧一次完整观察的预算。轮到某个角色时，宿主重新查看该角色所在的房间。队列只记整数标记、预计工作量和优先级，不保存物品列表、模型回复或确认权限。

把 [ObservationBudget.cs](ObservationBudget.cs) 放入 C# 8 / .NET Standard 2.1 项目，或把 [observation_budget.gd](observation_budget.gd) 放入 Godot 4.8 项目。两个文件都能单独使用。

一个角色有多个独立范围或不同观察的预计费用不同时，用这个调度器。如果一次完整观察可以覆盖该角色的全部变化，且宿主允许临时提高单帧上限，可选 [BurstBudget](bursts/USAGE.md)。

```csharp
using LSM.GameAI.Cooperation;

static class BudgetExample
{
    public static void Run()
    {
        var budget = new ObservationBudget(1, 2, 2, 1); // 世界代次、角色数、队列容量、每帧预算
        for (int a = 1; a <= 2; ++a)
        {
            budget.Bind(1, a, 1, 0); // 角色代次 1，修订号 0
            string result = budget.Offer(1, a, 1, 0, 7, 10, 13); // 房间 7，第 13 帧起失效
            if (result != "queued") throw new System.InvalidOperationException(result);
        }
        budget.Step(10, j => System.Console.WriteLine(j.Actor)); // 输出 1
        budget.Stop(1, 2, 1, 0);
        budget.Step(11, j => System.Console.WriteLine(j.Actor)); // 不再回调
    }
}
```

```gdscript
const Budget := preload("res://observation_budget.gd")

func example() -> void:
	var b := Budget.new(1, 2, 2, 1)
	for a in [1, 2]:
		b.bind(1, a, 1, 0)
		var result := b.offer(1, a, 1, 0, 7, 10, 13)
		if result != "queued":
			push_error(result)
			return
	b.step(10, func(j): print(j.actor))
	b.stop(1, 2, 1, 0)
	b.step(11, func(j): print(j.actor))
```

## 接入实际场景

* 在游戏主线程调用。玩家接管、撤销授权或停止时，**宿主立即停止角色并作废旧凭证**，然后通知队列。即使停止消息比绑定更早到达，同一或更早的版本也无法恢复。改目标后提高修订号再 `Bind`，槽位换人后提高角色代次。读档时用更高的世界代次 `Reset` 并重新绑定所有角色。待处理请求不存档。
* 角色槽位从 1 开始。角色数、容量、每帧预算各限 1 至 4,096。配置错误时 C# 抛异常，Godot 保持 `epoch == 0`。世界和角色代次为正，修订号与仿真帧号非负，采用有符号 64 位整数。范围编号为非负 32 位整数。传入宿主单调时钟的当前帧号。`Offer` 无法替代显式绑定。
* 用 `Interested(x, y, radius, dirtyX, dirtyY)` 测试变化的格子是否落在角色周围的正方形内。负半径表示全部刷新。移动时同时考虑起点和终点，另行覆盖遮挡、远端依赖和权限变化。一次完整观察用同一范围编号。执行时重新检查距离、视线、权限和实例。保留全部可能竞争的对象。缺角色或候选时推迟裁定，必要时要求重看，不能从不完整的观察里选出胜者。
* `Offer(..., now, expires, cost=1, urgent=false)` 成功时返回 `queued` 或 `coalesced`。世界、角色、代次、修订号和范围全相同时才合并，保留初次入队时间、最早截止时间、最高费用和紧急程度。提升优先级后排到紧急队尾。满队时最多回收一个过期槽位，否则返回 `full`，保留有效请求。`too_costly` 会撤掉原先低估费用的同一请求。对 `expired`、`stale`、`invalid` 和 `busy` 分别处理。需要重试时由宿主记录待刷新状态并核实版本。
* 每个递增帧号调用一次 `Step(now, observe, softMicroseconds=0)`。同步回调里可以立即停止、重绑或重载。嵌套入队或调度返回 `busy`。两队都有任务时，最多连续取三个紧急任务，随后取一个普通任务。预算不足时保留队首，避免昂贵观察反复被跳过。这个规则只保护已入队且持续有效的请求，过载、换人和过期仍会造成漏观测。
* 到达截止帧即失效。`Units` 是本帧派出的工作量，每清理一项过期任务另计一个单位 `Expired`，两者之和不超过预算。`OldestDelay` 只统计本帧已派出的任务。`Pending` 包含尚未清理的过期项。状态包括 `drained`、`budget`、`elapsed`、`reset`、`duplicate`、`stale`、`invalid` 和 `busy`。可选耗时上限只在两项工作之间检查，单次回调可能超时。确定性回放保持默认值零。

每个请求占一个槽位和一个截止时间索引。单次出队除回调外需 O(log 容量) 操作。作废某角色时立即清理其全部槽位，不占用后续帧预算。跨读档累计满足 `QueuedCount = Count + DispatchedCount + CancelledCount + ExpiredCount`。派出次数只记录尝试，包含抛异常的 C# 回调。合并和拒绝另外计数。帧耗时应与漏观测数、距离上一次实际观察的帧数一起看。

## 复现

使用 Python 3.11、.NET 10 和本机 Godot 4.8，在仓库根目录运行

```powershell
python experiments/coop09/budget/tests/verify.py --engine .artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe
```

独立列表实现计算 11,963 次操作的预期结果，两端逐项核对回调、状态和计数。另测 4,096 个槽位同时到期、回调内停止、优先级压力、读档和耗时限制。脚本使用隔离临时项目和仓库的空 NuGet 源。
