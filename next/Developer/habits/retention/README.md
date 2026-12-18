# Carry gestures across a save

[简体中文](README.zh-CN.md)

For each world, slot and actor, copy [GestureRetention](runtime) beside [GestureHabits](../runtime) and [GestureDirection](../../direction/runtime) in the kit runtime. Create one instance on the game thread. It owns both helpers, uses the embedded gesture player and forwards only the scorer’s proposal. A local skip stays a skip.

```csharp
var cues = new GestureRetention("fen", "leaf", "keeper",
    new[] { "nod", "flash" }, new[] { "grant/soft" }, profileText);
if (!cues.Ready || (loading && !cues.Restore(savedText, nowMs, saveRevision))) return;
var line = cues.Begin(worker, nowMs, frame);
```

```gdscript
var cues := preload("res://addons/gamecue_reader/gesture_retention.gd").new(
    "fen", "leaf", "keeper", ["nod", "flash"], ["grant/soft"], profile_text)
if not cues.is_ready() or (loading and not cues.restore(saved_text, now_ms, save_revision)):
    return
var line := cues.begin(worker, now_ms, frame)
```

Use a [GCH1 profile](../README.md) for your catalog. The constructor also accepts `allowRepeat` and `traits`. Optional Begin arguments are role, words, TTL and observation. Keep the [direction callbacks](../../direction/README.md) on this same instance. Tick every frame, replace the pose weight even at zero, and call ConfirmVisible only for an actual on-screen contribution at the sampled time. End the line or Interrupt on exit. `Played` returns a copy. A zero reply enters recent memory, and only a zero witnessed by the game on the resolving speaking tick adds `none` to Played. A timeout or an unseen pose adds no receipt.

A silent beat returns `no_candidate`. It interrupts any earlier cue and records a valid observation, without spending a story request. A new line can still ask 100 ms later. If an actual request went out, the usual cooldown applies.

## Save contract

* After callbacks, call `cues.Capture(nowMs, saveRevision)` or `cues.capture(now_ms, save_revision)`. While active, use the last tick time. Idle captures advance time. **Never overwrite a save with an empty result.** Persist the text and an independent revision atomically in your own save system. Use a distinct revision per checkpoint and pass that expected number on reload.
* Time and revision are integers in [0, 2⁵³−1]. Use monotonic simulation milliseconds. If the game lacks a clock, accumulate unpaused simulation deltas. Restore rebases ages to the supplied clock, freezing time offline. Keep the newest 64 confirmed receipts for up to eight simulation weeks. GCM1 recent events and GCR1 weekly buckets retain their own limits.
* Restore checks the 1,800 ms decision gap even across the one-week or 16-decision cutoff. A recent confirmed receipt for a tracked moment must have a matching GCR1 count for that week, beat, tone and gesture. Older receipts no longer identify the moment, so they can explain at most one count each for their week and gesture. A full receipt log can leave additional counts from earlier decisions. A receipt can also outlive its weekly bucket.
* Restore cancels work even on failure. After rejection or clock rollback, retry with the correct snapshot or deliberately reset via `Clear(nowMs)` / `clear(now_ms)`. Pending lines, pose phase and in-flight requests never resume.
* GCHS1 contains the revision, ordered catalog, unchanged GCM1 and optional GCR1 text, aged receipts and a SHA-256 checksum. Preserve ASCII and LF exactly (16 KiB maximum), identity and catalog/moment order. The profile stays external. Older standalone streams lack the complete receipt log. The checksum catches damage. The game owns authentication and rollback protection.

## Check save and reload

Run from the built or extracted developer folder containing `habits` and `DevKit`. This PowerShell example uses Python 3.11+ and the .NET 10 SDK.

```powershell
python -X utf8 -I -B -S habits/retention/check.py --kit DevKit --scratch $env:TEMP --dotnet (Get-Command dotnet).Source
```

You can use `--engine $godotConsole` for the Godot 4.8 console executable or `--editor $unityEditor` for Unity 2022.3’s `Unity.exe`, alone or alongside `--dotnet`.

A synthetic provider accepts one proposal or returns zero. With director repeats allowed, the same cue changes from `nod` to `flash` after a confirmed nod and reload. Each host checks six exact snapshots and 40 invalid saves against the original Python fixtures. Separate history checks round-trip 13 valid saves and reject 13 contradictory saves with valid checksums. No renderer or real model provider runs.
