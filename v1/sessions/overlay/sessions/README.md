# What if the player changes their mind twice?

[简体中文](README.zh-CN.md) · [Developer guide](../GUIDE.md) · [Scenarios](streams.json) · [Godot driver](stream.gd.inc) · [C# driver](stream.cs.inc)

Before you start, call `port.configure_edits(6)` in Godot or `port.ConfigureEdits(6)` in C#. The default two follow-ups are too short for this example. Preview “play rain”, then “loop the wind clip”, then “mute the rain clip”. Press **Previous** to see “loop wind” again. Press **First** to see “play rain”. Say “undo” to dismiss the whole request. The game should have applied zero changes.

`DialoguePort` remembers successive distinct previews for this actor, scene and time window. A choice holds an action ID and an object ID. Returning to one drops its later branch and requests a new preview from the live world. The edit trail cannot authorize a write. Undo after an actual effect belongs to the game's transaction or save system.

## Wire up an input box

[Load the reader and vocabulary](../DevKit/START.md). Give objects stable IDs and generations. Retain a public `SpeechGlossary` even when the corresponding objects leave the scene. Otherwise “get the blue cup” might lose the very word that distinguishes it from the red one. Supply only perceptible objects and defer private state to the permission check.

| Event | Godot | C# |
| --- | --- | --- |
| Set up a port for this actor, optionally allowing six replies | `port.configure_edits(6)` | `port.ConfigureEdits(6)` |
| Game asks “Which clip should I loop?” | `port.offer("loop", tick)` | `port.Offer("loop", tick)` |
| Start of typing or speech, invalidate the old authorization | `draft = port.begin(tick)` | `draft = port.Begin(tick);` |
| Final text for this draft arrives | `view = port.submit(draft, text, tick)` | `view = port.Submit(draft, text, tick);` |
| Player requests the previous choice | `view = port.revisit_previous(tick)` | `view = port.RevisitPrevious(tick);` |
| Player requests the original choice | `view = port.revisit_first(tick)` | `view = port.RevisitFirst(tick);` |
| Player confirms the displayed action and target | `port.confirm(view, tick)` | `port.Confirm(view, tick)` |
| Check again and call the host before the effect | `port.settle(view, tick)` | `port.Settle(view, tick)` |
| Cancel, leave or switch actors | `port.stop()` | `port.Stop();` |

- Hold the exact view shown on screen. Only show confirmation for a preview. Check the return value at both transitions. An old copy, a repeated receipt or an expired ticket cannot execute.
- Use one monotonic clock. Constructor `window` defaults to 180 ticks, range 1 to 36,000. An offer or the first preview starts the clock. Edits never extend it. The default is two replies, configurable from 2 through 16. Reconfiguration stops the old session even if the new value is invalid.
- Advance the shared world clock once per frame with `ledger.advance(tick)` or `ledger.Advance(tick)`. A reservation expires at the earlier of the dialogue deadline and the current ticket's lifetime. For example, an offer at tick 10 with a window of 60 expires at tick 70 even after a revision at tick 65. A second actor may then claim the item. Backdated drafts and offers are rejected.
- Revisiting a choice rechecks its verb and ID, even if two objects share a label. If a guard or effect stops another actor, the ledger releases only that actor's ticket at callback exit. Do not advance the clock, confirm or settle recursively from a callback.
- Discard drafts if an object changes generation or the scene changes during input. Cancellation, loading a new world, expiry and settlement end the sequence. If no previous distinct choice exists, ask again. Gamepad buttons can call the two revisit methods directly.
- The observation callback returns the current complete view for one actor. A permission callback returns an empty string for approval. The application callback performs the effect and checks the actual result. The host handles interruption, collision, story boundaries and persistence for actions spanning frames. A new input after confirmation must interrupt any preparatory motion.

## Replay

Run from the kit root. The first command needs Python 3.11+ and .NET 10 SDK. The second adds Godot 4.8 console and the managed runtime shipped with Unity 2022.3. Set both variables to installed executable paths.

```powershell
python -I -B -S sessions/check.py
python -I -B -S sessions/check.py --engine $godot --editor $unity --out ../session-traces
```

Each scenario contains `steps` of `[input, event, expected route, expected verb, expected target]`. Only prompts and the event schedule reach the engine. `reserve` leaves a confirmation open until the next input, `late_draft` delivers an obsolete transcript, `late_deny` revokes permission after confirmation and `replace_after` swaps the object. `commit` attempts confirmation and settlement, then deliberately retries and checks the applied pair. Choose a fresh output directory. Traces omit transcripts and may contain internal IDs.
