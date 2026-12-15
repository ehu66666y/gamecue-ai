# Undo a verified local change

[简体中文](README.zh-CN.md) · [C# mixer](Mixer.cs) · [Godot mixer](mixer.gd)

An optional game-thread adapter for **one reversible integer setting per actor**. The sample accepts “mute music” or “静音音乐”. After a verified mute, a separate button can offer **Music · 0 → 65**. The player must confirm that exact review. Only the game can write the level.

Use it for a setting whose complete effect you can safely compare, restore and read back. Leave purchases, messages, consumed items, progression, save writes and other irreversible actions outside this adapter.

## Open a review from text

`UndoPort.RequestsReview(line)` and `Undo.requests_review(line)` recognize complete phrases such as “undo”, “undo the last change” and “revert that change”. Check a phrase only when the host has one unspent, verified, reversible change within its original deadline. On a match, call `Review` or `review` to recheck the live state. Display the difference and bind that exact new handle to a separate confirm button. No text can authorize a write.

Retire the old button and pending command at the first keystroke. Invalidate the opportunity on any other submission, a new edit after opening a review, scene switch, loss of control or expiry. A review cannot extend the deadline. There is no background work, persistence or network access.

## Connect the game

With a loaded speech head and the world's shared ledger, create one mixer for the local actor. In Godot initialize a new ledger with `reset(1)` first. Keep the port private to the game. The review contains display values and serves as a single-use, in-process handle. Never reconstruct, serialize or send it to the reader.

```csharp
// using LSM.GameAI.Cooperation;
var mixer = new GameCueSamples.Mixer(model, world, "dj");
CommandPort.View OnText(string line, long tick) => mixer.Ask(line, tick);
bool OnConfirmCommand(CommandPort.View view, long tick) => mixer.Confirm(view, tick);
bool OnSettleCommand(CommandPort.View view, long tick) => mixer.Settle(view, tick);

// Display After → Before. Bind the returned object to a separate restore button.
UndoPort.Change OnReviewUndo(long tick) => mixer.Undo.Review(tick);
bool OnConfirmUndo(UndoPort.Change shown, long tick) => mixer.Undo.Confirm(shown, tick);
```

```gdscript
extends Node
const Mixer := preload("res://mixer.gd") # Copy mixer.gd beside project.godot.
var mixer: Mixer

func bind_game(model, world) -> void:
    mixer = Mixer.new(model, world, "dj")

func on_text(line: String, tick: int) -> Dictionary:
    return mixer.ask(line, tick)

func on_confirm_command(view: Dictionary, tick: int) -> bool:
    return mixer.confirm(view, tick)

func on_settle_command(view: Dictionary, tick: int) -> bool:
    return mixer.settle(view, tick)

# Display after → before. Bind the returned dictionary to a separate restore button.
func on_review_undo(tick: int) -> Dictionary:
    return mixer.undo.review(tick)

func on_confirm_undo(shown: Dictionary, tick: int) -> bool:
    return mixer.undo.confirm(shown, tick)
```

These are separate UI events. Keep the original review until the second click. Use fresh simulation ticks from one clock. Hide the option on a null or empty review.

## Adapt another setting

1. Bind `UndoPort` to the same world, actor and real `DialoguePort.Settle` or `CommandPort.Settle` method. Route original settlement through `UndoPort.Settle`. It returns the forward result. A fresh input clears the slot before recognition starts, including an edit, “cancel” or “undo”. An unrelated actor cancelling their own claim leaves this slot alone.
2. In the original game callback, allowlist the precise verb and target. Capture the prior value, apply once, advance the field revision and read back. Only then call `Record(world, action, before, after, revision)` once. An attempted record is provisional until the real settlement and ledger both verify. A missing, repeated or rejected record leaves no offer.
3. At review and confirmation, recheck active control, permission, save epoch, target ID, generation, revision and exact current after-value. Replace a target with a **new generation**. Every writer must advance the revision, including on a change away and back to the same value. Keep versions monotonic and end the session before they wrap.
4. Confirmation takes a short claim on the same target. Inside the synchronous restore callback, repeat the checks, call `canWrite()` once immediately before the compare-and-set, increment the revision and verify readback. Do not yield, dispatch signals or invoke unrelated callbacks between the check and write. A failed acknowledgement can follow a real write. Re-read the game and never retry automatically.
5. Call `Invalidate()` at every input onset and on manual takeover, disable, logout or unload. Stop the command stream too. Recreate the adapter on world or actor replacement. On save load reset the ledger to a higher epoch. The sample's exclusive deadline is settlement tick + 30, so a change at 3 expires at 33. Reopening cannot extend it. Production windows accept 1–36,000 ticks. Godot uses the same method names in snake_case.

## Run locally

From the kit root, pass one or more existing executable paths. Run `python reversible/check.py --help` for options. For example, `python reversible/check.py --engine "$GODOT_CONSOLE" --editor "$UNITY_EDITOR" --dotnet "$DOTNET_EXE"`. Temporary projects are isolated. The Unity check invokes bundled Roslyn and Mono without starting the editor.

[Recorded checks](evidence.json) cover the real reader and in-memory mixer on Godot 4.8, Unity 2022.3.62f2c1 with C# 8 and .NET Standard 2.1, and .NET 10. They compare the forward result, review availability, restoration result, final level, revision and call count. The sample does not exercise an audio driver or graphical player.
