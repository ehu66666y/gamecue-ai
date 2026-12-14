# Two NPCs, one sketch · 0.9 experiment

[简体中文](README.zh-CN.md) · [Archive desk in C#](../testbeds/ArchiveDesk.cs) · [Archive desk in GDScript](../testbeds/archive_desk.gd)

Lei spots a blue sketch. Ami gets a hint to look west. While the sketch is covered, Ami hears a sound but has no target for “Index the blue sketch.” After Ami gets a turn to look, both NPCs can see the same sheet. If the player approves both previews, who gets to index it? What if the player stops the winner halfway through?

The teaching scene deliberately uses two NPCs, one shared sheet and one verb. Its entire write is a counter increment. Follow `Gather` and `Exercise` in the C# testbed, or `gather` and `exercise` in Godot, to see where a game would supply observations, collect approval and check its own state.

## Wire the game loop

Create one `ClaimRoom` per loaded world on the host simulation thread ([C#](ClaimRoom.cs), [GDScript](claim_room.gd)). Each registered NPC has private observations and previews. The room owns the [C# board](ClaimBoard.cs) or [Godot board](claim_board.gd). The host supplies time, priority and permissions. Keep the board and its leases out of model input and saved data.

| Tick in the ordinary replay | Host action |
| --- | --- |
| 0 | `Register` each NPC with a unique seat, name and allowed verbs. `Publish("sheet.blue", 1, true, 0)` opens generation 1. Use one stable resource ID across actors and verbs. |
| 0–1 | Feed each actor’s own evidence and allowed items to `Senses(actor).Sample`. A hint can schedule another look. It cannot supply a visible item, a peer’s preview or consent. |
| 2 | Call `Commands(actor).Ask` with that actor’s current frame. Show the preview. Only after explicit approval, call `Offer` with that same display and a current matching frame. The test simulates this approval. |
| 2 | Collect all offers, then call `Resolve(2)` once. Its result counts new leases. A second call returns `-1`. Advancing to tick 3 first discards unresolved offers. |
| 3 | With a fresh frame, call `Confirm` using the approved display and a host guard. Only a winner that passes the guard starts. A loser needs a new preview and approval. |
| 4 | Sample again and call `Settle` with the same display, a guard and a synchronous write-and-verify callback. Recheck permission and the live object in the guard. Return `""` to allow or a reason such as `"denied"` to block. |

An accepted offer only joins the round. The highest eligible host priority (0–3) wins each free resource. Ties rotate from the seat after that resource’s last winner. Arrival order does not break ties, and higher priority cannot evict a current lease. Different resources can have different winners in the same round.

In a fresh room, Lei (seat 1) wins a 1–1 tie. With `expected == 2`, the [Godot testbed](../testbeds/archive_desk.gd) gives Ami (seat 2) priority 2 against Lei’s 1. For each seat `i` it then tries to raise the priority and extend the lease. The second call must fail.

```gdscript
require(room.offer(i, displays[i], views[i], 2 if expected == 2 and i == 2 else 1, 5), "consent")
require(not room.offer(i, displays[i], views[i], 3, 100), "duplicate refreshed lease")
```

Drive `Advance(tick)` with a nondecreasing host clock even on idle ticks. The five-tick lease offered at tick 2 expires **at tick 7**. An earlier preview deadline shortens it. Repeating the offer or publishing the same open generation cannot extend it.

## Interruptions and missing acknowledgements

- **Stop or take over immediately.** Call `Interrupt(actor)` on new input, manual takeover or lost permission. If an observation is also queued, stop it separately as in [Manifest.cs](../crowd/Manifest.cs). A new `Ask` supersedes the previous request. A stop inside the guard still prevents the write.
- **Recheck the whole visible set.** A change in scene revision, distance, visibility or even a visible neighbor can invalidate a queued, awarded or running request. Reordering identical observations is fine. Use the newest frame even when its contents match. Late or foreign packets rejected by `Sample` do not replace it.
- **Retire old authority.** Call `Unregister` before reusing a seat, even for the same name. Call `Dispose` before unloading or restoring, then build a fresh room. The reload case restores a clue’s age. Old previews and leases cannot be used to act in the new room.

The important boundary is inside [ClaimRoom.Step](ClaimRoom.cs). The room consumes the lease and closes that generation **before** invoking the effect.

```csharp
bool Apply(Interaction command) => Active() &&
    board.Spend(r.Award, actor, r.Serial, r.Slot, r.Generation, tick) && effect(command);
```

| Replay case | Callback entries | Verified | What the host knows |
| --- | ---: | ---: | --- |
| `stop_in_guard` | 0 | 0 | Stopped before spending. If the sheet stays available, a fresh approved request can compete. |
| `duplicate` | 1 | 1 | The second confirmation and repeated settlement cause no extra write. |
| `lost_ack` | 1 | 0 | The counter changed, then the callback returned false to simulate a missing acknowledgement (ACK). |

**A false settlement result alone cannot tell you whether a write happened.** Track callback entry separately. If the outcome is unknown, inspect authoritative game state before publishing a newer generation. Never retry a spent generation, even with fresh consent. The room prevents reuse in memory. A game that needs protection across crashes or reloads must persist and reconcile its own changes.

## Reproduce from the repository root

Use Python 3.9+ and the .NET 10 SDK. These commands run the C# checks.

```sh
python -I -B -S experiments/coop09/replay.py
python -I -B -S experiments/coop09/claims/checks/run.py
python -I -B -S experiments/coop09/claims/edge/run.py --dotnet-only
python -I -B -S experiments/coop09/crowd/check.py
```

For a Windows comparison, set `$engine` to the Godot 4.8 console executable and `$editor` to Unity 2022.3’s `Unity.exe`. The Unity path selects its compiler and bundled Mono runtime. These commands do not launch Play Mode or test IL2CPP. `--out` requires a new directory.

```powershell
$trace = Join-Path .artifacts ("archive-" + [guid]::NewGuid().ToString("N"))
python -I -B -S experiments/coop09/replay.py --engine $engine --editor $editor --out $trace
python -I -B -S experiments/coop09/claims/checks/run.py --engine $engine
python -I -B -S experiments/coop09/claims/edge/run.py --engine $engine
python -I -B -S experiments/coop09/crowd/check.py --editor $editor
Import-Csv (Join-Path $trace "dotnet.csv") |
    Where-Object { $_.case -in "stop_in_guard","duplicate","lost_ack" -and $_.reverse -eq "0" -and $_.favored -eq "1" -and $_.zh -eq "0" } |
    Format-Table case,granted,began,effects,verified
```

## What the checks measure

The [archive replay](../replay.py) produced matching normalized CSVs on .NET, headless Godot and Unity’s Mono. Its 192 schedules cover 24 cases × 2 offer orders × 2 priority setups × 2 languages. Each host logged 1,520 observations, 184 grants, 160 starts and 32 callbacks. Of those callbacks, 24 verified and 8 deliberately lost the ACK. Most schedules exercise refusal or cancellation, so dividing 24 by 192 gives no accuracy estimate.

[Board checks](checks/run.py) generate 27,465 operations including all 24 arrival orders for four bidders and contention up to 256 actors. [Room checks](edge/run.py) matched .NET and Godot across 74 cases and 1,328 operations, including guard interruptions, recursive settlement, seat turnover and reload. Compare [Probe.cs](edge/Probe.cs) and [probe.gd](edge/probe.gd) for the exact callbacks.

The [manifest simulation](../crowd/README.md) compares [forward and reverse runs](../crowd/Manifest.cs) against an [independent Python calculation](../crowd/check.py). .NET and Unity’s Mono agreed. Each row below covers **one ordering on one runtime**.

| Measurement | Result |
| --- | --- |
| Coverage | 256 simulated observers saw 2–8 entries at a time across 65,536 changed rows. |
| Observation queue | 17,984 looks dispatched, 64 cancelled (32 stops and 32 seat changes), 128 expired. Fresh confirmation and settlement samples are additional. |
| Changes and delayed input | 48 seat changes overall, 1,280 delayed packets rejected. |
| [Contention](../crowd/Races.cs) | 130 awards, 34 in-memory marks, 17 acknowledged and 17 deliberately unacknowledged. |
| Reuse | All 34 attempts to reopen spent generations failed. No stale or duplicate marks occurred. |

These are scripted, single-threaded simulations with synthetic observations. They measure the specified decisions and state changes. They provide no estimate of frame time, general language accuracy, real-world sensing or physical control.
