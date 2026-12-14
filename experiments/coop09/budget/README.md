# Scheduling fresh observations

[简体中文](README.zh-CN.md) · [Load study](study/README.md) · [Handling bursts](bursts/README.md)

This teaching example gives two companions one complete look per tick. Each callback asks the game to inspect the actor's own room again. The queue holds integer stamps, estimated work and a priority flag. No object list, model response or confirmation travels with the job.

Copy [ObservationBudget.cs](ObservationBudget.cs) into a C# 8 / .NET Standard 2.1 project or [observation_budget.gd](observation_budget.gd) into a Godot 4.8 project. Neither file needs a package.

Choose this scheduler for several independent scopes per actor or variable work estimates. When a single complete look covers every change affecting an actor and the host can raise the per-tick ceiling, see [BurstBudget](bursts/USAGE.md).

```csharp
using LSM.GameAI.Cooperation;

static class BudgetExample
{
    public static void Run()
    {
        var budget = new ObservationBudget(1, 2, 2, 1); // epoch, actors, slots, units per tick
        for (int a = 1; a <= 2; ++a)
        {
            budget.Bind(1, a, 1, 0); // generation 1, revision 0
            string result = budget.Offer(1, a, 1, 0, 7, 10, 13); // room 7, expires at tick 13
            if (result != "queued") throw new System.InvalidOperationException(result);
        }
        budget.Step(10, j => System.Console.WriteLine(j.Actor)); // 1
        budget.Stop(1, 2, 1, 0);
        budget.Step(11, j => System.Console.WriteLine(j.Actor)); // no callback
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

## Host contract

* Run on one game thread. Revoke permissions, stop the character and invalidate any live tickets **immediately in the host**. Then notify this queue. A stop blocks the same or older context even if it arrives before a bind. Use `Bind` with a newer revision after a change of intent, a higher generation when reusing a slot, and `Reset` with a higher epoch on reload. Bind all actors again after reset. Never save pending requests.
* Actor slots start at 1. Actors, queue capacity and units per step each range from 1 to 4,096. Invalid configurations throw in C# and leave `epoch == 0` in Godot. Use positive epochs and generations, nonnegative revisions and monotone simulation ticks, and a nonnegative 32-bit scope. Stamps are signed 64-bit integers. Pass arrival time from the host clock. A producer cannot advance the actor's context through `Offer`.
* On an edit, test `Interested(x, y, radius, dirtyX, dirtyY)` against the actor's square of cells. Negative radius refreshes all. Cover both ends of a move, changed blockers, remote dependencies and permission changes. Use a stable scope for a whole observation. At dispatch rerun range, sight, access and instance checks. Keep all plausible alternatives together. If a required actor or candidate is missing, defer arbitration or ask for another look. A partial refresh cannot establish a winner.
* `Offer(..., now, expires, cost=1, urgent=false)` returns `queued` or `coalesced`. Matching world, actor, generation, revision and scope preserve the original wait, earliest deadline, highest cost and urgency. A promotion joins the urgent tail. A full queue reclaims one expired slot if possible. Otherwise `full` leaves live work intact. `too_costly` also retires any underpriced duplicate. Handle `expired`, `stale`, `invalid` and `busy` explicitly. Retain a host-side dirty flag for retries while the context remains valid.
* `Step(now, observe, softMicroseconds=0)` accepts one increasing tick at a time. Use a synchronous callback. It can stop, rebind or reset immediately. Nested offers and steps return `busy`. With both queues occupied, at most three urgent dequeues precede a routine dequeue. An expensive head waits for the next budget without losing its position. This protects admitted, continuously valid work. Overload, replacement and deadlines can still prevent service.
* The deadline is exclusive. `Units` counts dispatched cost, `Expired` counts one maintenance unit per due dequeue. Their sum stays within the budget. `OldestDelay` covers dispatched jobs only. `Pending` includes due entries until removed. Step status is `drained`, `budget`, `elapsed`, `reset`, `duplicate`, `stale`, `invalid` or `busy`. The optional elapsed limit checks between items. One callback can overshoot. Leave it at zero for deterministic replay.

Each pending job occupies one slot and one indexed deadline. A dequeue costs O(log capacity) plus the callback. Immediate actor invalidation removes that actor's slots outside the step allowance. Across reloads, `QueuedCount = Count + DispatchedCount + CancelledCount + ExpiredCount`. A dispatch counts an attempt, including a throwing C# callback. Track coalesces and rejections separately. Measure missed requests and time since last fresh view alongside frame cost.

## Reproduce

From the repository root with Python 3.11, .NET 10 and a local Godot 4.8 executable, run

```powershell
python experiments/coop09/budget/tests/verify.py --engine .artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe
```

An independent list implementation computes expected outcomes for 11,963 operations. Both ports compare each callback, status and counter. Separate tests cover a 4,096-slot expiry burst, stops during callbacks, priority pressure, reloads and the soft clock. All builds use isolated scratch projects and the repository's empty NuGet sources.
