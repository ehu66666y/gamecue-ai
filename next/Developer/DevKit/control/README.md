# Interrupt a walk

[简体中文](README.zh-CN.md)

Use `MotionPort` for one character walking to a named destination. The sample courier crosses three cells. Its first two steps leave an automatic direction set. Interrupt it after either step and inspect both the cell and the direction before processing player input.

This optional adapter owns a private speech reader and `CommandPort`. It declares only `walk`. The original port reserves the actual target on confirmation and releases it on cancellation or settlement. The game owns the position, permission checks, stop control and final readback. Existing users keep their current behavior until they opt in.

## Wire the controls

Start with `CSharp/Samples/Courier.cs` or `Godot/samples/courier.gd` in the unpacked kit. Use the same model as the stock desk. Share one interaction ledger and one monotonic simulation clock across characters. Keep a strong reference to the host for the life of its port.

| When | C# with LSM.GameAI.Cooperation | GDScript |
| --- | --- | --- |
| Connect once | `host.Connect(model, world)` | `host.connect_actor(model, world)` |
| Player submits text | `port.Begin(text, tick, deadline, requireReview)` | `port.begin(text, tick, deadline, require_review)` |
| Optional reviewer replies | `port.Review(r, verb, target, tick)` | `port.review(r, verb, target, tick)` |
| Player approves the displayed destination | `port.Confirm(r, tick)` | `port.confirm(r, tick)` |
| Each simulation tick, including waits | `port.Step(r, tick)` | `port.step(r, tick)` |
| Arrival reported | `port.Finish(r, tick)` | `port.finish(r, tick)` |
| Edit, stop button, disable, unload | `port.Stop()` | `port.stop()` |
| First manual input, before writing player motion | `port.TakeOver()` | `port.take_over()` |
| Player explicitly hands back control | `port.ReturnControl()` | `port.return_control()` |

1. Submit “Walk to the gate.” or “前往大门。” at tick 1 with deadline 20. Keep the returned request `r` on the game thread. A null result or a phase other than `preview` disables confirmation. Bind the button to this exact request on press. Show the verb and destination from `r.View` or `r.view`.
2. With review enabled the request first waits in `review`. Associate the original request with the pending job locally. Marshal a reply back to the game thread with the **current** tick. Only one exact agreement on `walk` and `gate` can open that preview. Disagreement consumes the request. A delayed result for an old request cannot act on its replacement. Keep the request, ledger and port away from the model. Never submit model output through Begin. Call Stop on edits immediately, before any debounce or asynchronous task.
3. Confirm at tick 2. The target is reserved and the courier stays in cell 0. Step at tick 3. The cell and automatic direction both become 1. Take over immediately. The cell stays 1 and direction becomes 0 before the call returns. A subsequent manual write survives late steps and completion calls. ReturnControl permits fresh input only.
4. For a complete run, submit and confirm again from cell 1. Two later steps reach cell 3 and halt. The phase is `arrived` until Finish runs the original settlement with fresh checks and verifies the actual cell and idle direction. Duplicate calls cannot repeat the effect. The host must keep ticking or stop explicitly while idle. Both the supplied absolute deadline and the reader lifetime are exclusive, including review and execution.

## Replace the courier

Implement `MotionPort.IHost` in C# or supply these five synchronous methods in Godot. Construct a port as shown in the sample. The actor ID, movement aliases, optional public glossary and lifetime belong to the host.

- **Observe / observe** returns a fresh permitted frame. Use stable named destinations. The port compares the entire observed frame, including measured distances if supplied. The sample keeps the courier's changing cell outside this vocabulary. Any change to the decision context requires a new preview. Increase the revision on loss and restoration of access, change generation on replacement, stop all actors before a load and reset the world to a higher epoch.
- **Allowed / allowed** reads current permission for the bound actor, verb, target, generation and world. Keep observation and checks free of side effects. Never enter another stream from a callback.
- **Move / move** prepares one bounded increment. Call the supplied write check exactly once immediately before the synchronous write. On refusal leave state untouched. Return `Moved` or `Arrived` only after observing the change, otherwise `Failed`. Godot uses uppercase enum names. Do not yield, enqueue a tween, retain input, or allow another callback between the check and write. The gate expires on return. Step reports whether the host acknowledged a move, even if an interruption follows during that tick.
- **Halt / halt** clears automatic movement, queued input and any owned path, then confirms idle synchronously. A false result latches `Faulted` or `is_faulted()`. Repair the host and call `Recover()` or `recover()` to check idle again. This cannot revive the old request. Keep a direct stop button independent of language recognition.
- **Verify / verify** reads back the destination and idle state during settlement. A failed readback ends the attempt. Inspect uncertain writes before any new input. C# callback exceptions propagate after cleanup.

Read `Phase`, `Reason`, `StartedAt`, `Steps` and `Halted` on the request, or their lowercase snake_case forms in Godot. The first acknowledged increment records the start. `cancelled` precedes movement, `interrupted` follows movement, `failed` records an unsuccessful operation and `verified` requires a successful readback. Partial progress remains at its last cell. A host that writes outside this contract can move independently of the port.

## Repeat the simulation

In the unpacked kit use Python 3.11+ and one or more installed hosts. The optional output file must be new.

```powershell
python -I -B -S control/check.py --engine $engine --editor $editor --dotnet $dotnet --out motion.json
```

The runner enumerates all 120 orderings of review, confirmation, step, cancellation and completion. Another 960 orderings start after one move. They interleave two further steps, a late reply, completion and one of eight triggers. These are stop, takeover, new text, disappearance, replacement, world reset, access withdrawal and deadline. The runner compares every trace with an independent calculation from event positions. It inspects residual direction on return and lets it affect the cell for three more ticks.

| Per host with the sample | Count |
| --- | ---: |
| Orders / actual starts | 1,080 / 965 |
| Cancelled before starting | 115 |
| Interrupted while moving / after arrival before verification | 645 / 240 |
| Verified completions before the trigger | 80 |
| Still moving on return / subsequent writes / drift in cells | 0 / 0 / 0 |

These counts matched Godot 4.8 headless, Unity 2022.3's managed compiler and Mono, and .NET 10. Additional checks cover contention, duplicate ticks, stale handles, nested callbacks, failed movement, stop failure and failed readback. This is a deterministic in-memory exercise. It measures simulation events. Test your own input loop, movement implementation and exported game separately.
