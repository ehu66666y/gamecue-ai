# Try a live request in your game

[中文](START.zh-CN.md) · [Batch checks with your own lines](README.md)

You can run this desk without Python, a server or an input package. Its only effect is an in-memory label. Start with a **blank project**. This lab includes the core runtime. Loading it alongside another GameCue release can duplicate assemblies, scripts or model assets.

## Godot 4.8

1. Copy both folders inside `Godot/` beside `project.godot`. You should have `res://addons/gamecue_ai/`, `res://addons/gamecue_reader/` and `res://samples/`.
2. Open [gamecue_desk.tscn](Godot/samples/gamecue_desk.tscn) and press **F6**. Enable **Chinese UI** on the root before running if desired.
3. When exporting, include the non-resource file `addons/gamecue_reader/speech.bin` in the export filters. Keep both addons. The scene and its two scripts in `samples/` are optional for your own project.

## Unity 2022.3

1. Copy the entire `CSharp` folder under `Assets/`. Check that `Assets/CSharp/Resources/GameCueLab.bytes` exists. Keep the runtime assembly definition in place.
2. Create an empty GameObject and add **GameCue → Stock Desk** ([GameCueDesk.cs](CSharp/Samples/GameCueDesk.cs)). Press **Play**. No canvas or event system is required. The sample fills the Game view.
3. In the Inspector, **Model** defaults to the packaged resource. For Chinese text, set **Chinese UI** before Play and assign a **Text Font** with Chinese glyphs if needed. To keep just the runtime, omit `CSharp/Samples/`. In a custom assembly, reference `LSM.GameAI`.

## A one-minute test

| Try this | What to look for |
| --- | --- |
| Press **Preview** with “Label the spool rack.” | `CLARIFY`. Only the spool and lantern are available. Neither gets a label. |
| **Show rack** and preview again | `PREVIEW` names the spool rack. |
| **Confirm target** | `RESERVED`. The rack still has no label. Press **Stop** or Esc. The reservation is released immediately. |
| Preview and confirm again. Choose **Withdraw access** | The pending request disappears. Restoring access still requires a new preview. |
| Restore access, preview, confirm and press **Apply label** | `VERIFIED`. Only the rack is tagged. The apply button is disabled again. |
| Preview “Stop!” and then “Do you have to label the spool every time?” | `CANCEL` and `NONE`. Neither enables confirmation. |

**Replace stock** starts a fresh batch. Editing the line, losing focus and waiting 30 seconds also clear a pending request. The sample uses an explicit second button so you can change the world between confirmation and the effect. Language recognition can miss a withdrawal. Always keep a direct stop control.

## Connect your world

Follow [LabelDesk.cs](CSharp/Samples/LabelDesk.cs) or [label_desk.gd](Godot/samples/label_desk.gd) for model configuration, vocabulary and callbacks. The UI is separate. Both examples share one ledger across actors in a world and use one configured reader per actor. Keep the host and its port alive on the game thread. Give the port exclusive use of the reader.

| Host responsibility | C# | GDScript |
| --- | --- | --- |
| Supply a reader and three callbacks | `new CommandPort(reader, Observe, Check, ApplyAndVerify)` | `Port.new(reader, observe, check, apply_and_verify)` |
| Show the returned view | `var view = port.Ask(text, tick);` | `var view := port.ask(text, tick)` |
| Reserve the displayed request on explicit approval | `port.Confirm(view, tick)` | `port.confirm(view, tick)` |
| Revalidate and attempt the effect once | `port.Settle(view, tick)` | `port.settle(view, tick)` |
| Take over, disable, unload or change context | `port.Stop()` | `port.stop()` |

Import `LSM.GameAI.Cooperation` in C# or declare `const Port := preload("res://addons/gamecue_reader/command_port.gd")` in GDScript. Pass an offered verb ID as a third argument to Ask only when answering an explicit question from your game. Submit the whole line. The port rejects input longer than 256 UTF-16 units. Truncation in a text field could hide a withdrawal at the end.

- **Observe** returns a fresh `TurnContext` or a dictionary with `actor`, `revision` and `items` for every step. Include only currently visible, permitted items and actions. Increase the revision even when access is withdrawn and restored between checks. Increase generation when replacing an object. Keep secret names out of the public glossary. A changed frame, including changed measured positions, can require a new preview.
- **Check** inspects the current actor, verb, target ID, generation and live permissions. It returns `""` only to allow, otherwise a short reason ID such as `denied`. Run it synchronously. It must never change the world.
- **ApplyAndVerify** checks authority at the write, applies the change synchronously and verifies the result. Return true only on success. A false result, exception or stop during this callback can leave an uncertain effect. Inspect the world before any new attempt. The port cannot undo writes or provide durable exactly-once delivery.
- **Bind each button to its displayed view** on press, including the second button. Keep the original object. Copying the Godot dictionary or looking up a newer pending request on release breaks that binding. `Pending` / `pending()` and `Running` / `is_running()` describe eligibility between steps. The view is a fixed display snapshot. New input retires both previews and reservations.
- **Keep time monotonic** across actors. The desk uses milliseconds and a 30,000-tick lifetime, including execution. Advance the shared ledger with the same clock for expiry while idle, or stop outstanding requests at the deadline as the sample does. Stop all ports on world replacement and reset the ledger to a higher epoch on load. Never restore a saved UI receipt.
- Keep callbacks short. Never yield, await or call another stream inside a callback. Queue multiplayer or asynchronous work separately under your own authority, cancellation and verification rules. The local ledger arbitrates actors in one process.

## When two places share a nickname

If “Willow” can mean either Willow Garden or Willow Pier, losing sight of the pier must not silently choose the garden. Give the glossary a second list of terms that require a longer name. Use public words only. Include each nickname in the first list and the full labels in the observed frame.

```csharp
var terms = new[] { "Willow", "Willow Garden", "Willow Pier" };
reader.SetGlossary(new SpeechGlossary(terms, new[] { "Willow" }));
```

```gdscript
var book := Reader.Glossary.new()
if not book.load_nouns(["Willow", "Willow Garden", "Willow Pier"], ["Willow"]):
    return
reader.set_glossary(book)
```

Without this policy the reader can resolve a short name to the only visible match. The list stores no owners, distances or permissions. Replace it only between turns, after stopping any pending request. A missing glossary makes incomplete-name detection heuristic.

## Repeat the checks

With Python 3.11+ in the unpacked kit, select the hosts you have. Each flag takes an executable path. You can supply one or several.

```powershell
python -I -B -S entry/check.py --engine $engine --editor $editor --dotnet $dotnet
```

The Godot check launches the scene headlessly and exercises both languages. The Windows Unity check compiles against Unity’s own assemblies and runs the desk logic on Mono. It never opens the Editor. The .NET 10 option checks the portable C# code. These tests cover stale presses, actor contention, stop, withdrawal, expiry and failed effects. Inspect the rendered UI and exported build on your target platform.
