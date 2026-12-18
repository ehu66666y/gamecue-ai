# One gesture per story question

[简体中文](README.zh-CN.md) · [C# 8](runtime/GestureTendency.cs) · [Godot 4](runtime/gesture_tendency.gd)

A glazier looks at a crack in a pressure gauge. Two poses have equal support. The game can give one priority because the other hand is occupied. If the author considers them interchangeable, the actor can favor the one seen less recently. With no evidence to separate them the actor continues the authored performance.

`GestureTendency` is an optional gate for games that use `GestureDirection` directly. It computes one candidate at line onset. The existing story worker can accept it or choose stillness. Ordinary dialogue and the base animation proceed immediately. It never selects a world action or runs a model on a frame callback.

## What changes

* A raw advisor prompts in catalog order. Direction already sorts a delegated catalog and maps each reply back to its original slot. With scores, Direction chooses the strongest eligible pose and uses the ID to settle ties. Sorting stabilizes a prompt but does not remove a model's preference for its first entry.
* This helper projects at most one candidate. It compares positive local scores first, positive host priorities second and last visible use third. A missing host key or zero priority disallows that pose. A never-seen pose precedes a recently played one. An exact tie skips the request. Renaming or shuffling IDs cannot settle it.
* A learned `GestureHabits.Scores` map already contains zero or one proposal. In that path the new benefits are explicit host permission and time checks. The tie rule applies to a host scoring several poses. Pass a local **host** ranking as the score map when the story worker is the only model. Empty scores mean no proposal. Null is invalid. Neither opens full-catalog delegation.
* `TtlMs` is the smaller of 15,000 ms and the remaining speaking window minus an author reserve. Skip when less than the host's measured minimum review time remains. The reserve allows the pose to become visible. These are host inputs, not measured guarantees. A skipped plan calls Direction with no worker to revoke previous work and refresh the scene without spending a request. It can still record a supplied observation.
* The original advisor checks eligibility again. If that private check excludes the candidate, keep the authored pose. There is no retry or second choice. This late rejection may use the advisor's 500 ms request interval. The helper cannot inspect the private eligibility set. Supply current availability before ranking.

## Integration

Copy the runtime file beside `GestureDirection.cs` or `gesture_direction.gd`. Use the matching DevKit. Keep one direction owner per actor and the exact catalog order used by its save. Use integer scores and host priorities in 0–1000. Catalogs contain 1–8 literal IDs. Supply up to 64 confirmed receipts, oldest first, for this same actor and save. A confirmed still receipt may appear as `none`. Do not pass recommendations, timeouts or invisible poses as receipts.

```csharp
var plan = GestureTendency.Choose(catalog, scores, allowedPriorities, played,
    remainingMs, reserveMs, minimumMs);
var ticket = plan.Begin(direction, worker, nowMs, frame);
```

```gdscript
const Gate := preload("res://addons/gamecue_reader/gesture_tendency.gd")
# On each new line, after the host has refreshed permissions.
var plan := Gate.choose(catalog, scores, allowed_priorities, played,
        remaining_ms, reserve_ms, minimum_ms)
var ticket := plan.begin(direction, worker, now_ms, frame)
```

Create a fresh plan for each onset and immediately begin it once. A plan is neither a permission nor a ticket. The diagnostic reason is `review`, `no_candidate`, `blocked`, `tie`, `budget` or `invalid`. For an actual review, check the returned ticket and Direction status. Missing worker, busy worker, expiry or refusal leaves the author in control. Continue the normal `Tick`, interruption and `ConfirmVisible` path with fresh permission and the original ticket. Replace the additive layer with zero on every skip. Never write a still receipt for a skipped beat.

## Existing owners and memory

The Third Chime already uses `GestureRetention`. Its onset computes habit scores once. Empty scores skip the worker. A valid zero updates recent history, and witnessed stillness can update weekly history. The visible frame callback is what records a played pose. Retention keeps up to 64 confirmed entries over eight weeks. It owns its direction privately. Keep that single owner. To use this gate in a future opt-in integration, put it **inside** the retention owner after scoring and before the existing direction call. Preserve its clock, skip reporting, ticket and receipt handling. This package does not patch that scene or its checkpoint format.

The acting sample uses a separate single-gesture director and bounded story queue. Its choices already contain at most one pose. No second gate or worker is needed there. In every path the 1.8 s decision interval, repetition policy, 2 s visible receipt window and line revision guards remain with their current owners.

## Offline checks

From a Developer folder with this directory at `tendency`, use Python 3.11+, .NET 10 and optionally the Godot 4.8 console executable. The test harness builds in disposable folders. When working with an unpacked SDK, supply `--kit` for the DevKit root and `--direction` for the direction runtime directory. Omit `--engine` for .NET only.

```powershell
python -I -B -S -X utf8 tendency/check.py --kit DevKit --direction direction/runtime --engine $godot
```

The fixture matrix contains 240 order permutations and 25 boundary cases. Two runs with reversed catalogs compare the exact first prompt and a second prompt containing weekly history. In-memory worker replies exercise skips, a deliberate zero, a prepared positive reply canceled by a new line and a stale visible callback. The timing line reports the mean of 2,048 warmed selections with eight poses and 64 receipts. It excludes the worker, rendering and startup. These tests do not estimate model quality, frame latency or how often a production game should move.
