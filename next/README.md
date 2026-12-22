# GameCue AI 0.9.7 · Developer kit

[简体中文](README.zh-CN.md) · [Integration skill](Developer/skills/gamecue-field/SKILL.md) · [Model skill](Developer/skills/gamecue-models/SKILL.md) · [Test record](TESTING.md) · [Stable SDK](../README.md)

> “Leave the harbor bell alone. Ring the other bell instead.”

The actor sees two bells. The new preview should name the reef bell, even when the harbor bell is closer. If the actor sees three bells with the same alias, ask which one. A later “No, cancel the whole order” retires the pending preview. Only the host may commit a change.

[GameCue AI 0.9.7](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7) · [Engine packages](engines/README.md) · [Results and limits](release/README.md). Use a blank project or a copy to prevent duplicate assemblies and add-ons.

> The original blind reader matched 656/704. After repair, 0.9.7 matched 676/704 on those same inputs and recognized all 112 withdrawals. [Results and data](release/README.md)

[Check requests and withdrawn actions](intent/README.md) · [See what five encoder files reused](Developer/checks/GATE.md) · [Remember gestures in Lantern Lane](Developer/DevKit/acting/README.md)

[Distinguish a part from its owner](Developer/parts/README.md) · [Ask for a reference hint](advice/README.md) · [Review Skill](../skills/gamecue-review/SKILL.md)

[When does the curator gesture?](gesture/README.md) · [Set gesture permissions and timing](Developer/tendency/README.md)

[Install the packages or try the sample](engines/README.md) · [Rebuild both packages](export_engines.py) · [Detect changes from partial observations](Developer/latent/README.md) · [Rank suggestions for review](Developer/review/README.md)

## Try 24 conversations

Use Python 3.11 or newer and the .NET 10 SDK. From a clean checkout at the repository root run

```sh
python -X utf8 -I -B -S next/build.py --out .artifacts/edge10
python -X utf8 -I -B -S .artifacts/edge10/order_check.py --out .artifacts/bells.json
```

The first command rebuilds the small language head from the repository's examples, verifies the complete kit and writes a new folder. The second runs the [two-bell lesson](Developer/ORDER.md) locally. Use new paths for another run. The source folder omits generated model files. Work from the built folder. No hosted service, API key or game engine is required for these two commands.

| Goal | Start in the built folder |
| --- | --- |
| Godot 4.8 | Copy both directories under `DevKit/Godot` to a blank project. Open `samples/gamecue_desk.tscn`, then press **F6**. Include `addons/gamecue_reader/speech.bin` on export. |
| Unity 2022.3 | Copy `DevKit/CSharp` into `Assets`. Add **GameCue → Stock Desk** to an empty GameObject. See [scene setup](Developer/DevKit/START.md). |
| Use your own world | Set aliases, generations and visible objects in a copy of the [tutorial data](Developer/field/README.md). To test disappearance, [open Stock Desk](Developer/DevKit/START.md), show the rack, preview and confirm it, then hide it before applying the label. Showing it again must require a fresh preview. |
| Give a speaker a habit | Run [The Third Chime](Developer/habits/play/README.md) or connect a [Unity rig](Developer/habits/unity/README.md). The local profile offers a gesture or skips the line. The story model can veto a gesture. [Save a receipt](Developer/habits/retention/README.md) only for a gesture or stillness the game actually showed. |
| Replace a model | Read the [reuse rules](Developer/ADAPT.md). Put trusted, supported model data in `Models/`. Inspect the plan with `python -X utf8 -I -B -S adapt.py --plan --lang en`. The source build omits external inference and conversion tools. |

## Change your mind in Godot

Import `DevKit/Godot/project.godot` from the built kit in Godot 4.8. Press **F5** to open the lost-property shop and **F2** to switch to the mixing desk. Try “Raise the piano”, “Lower it” and “No, the drums”. The only pending change should be to lower the drums. The piano should stay untouched. Press **Esc** to withdraw. Then try confirming a change and requesting an undo.

| [Night Mix](Developer/DevKit/mixing/README.md) | [Lantern Lane](Developer/DevKit/stage/README.md) |
| --- | --- |
| [![Piano remains at 60 while a restoration to 40 awaits confirmation](studio17/with-worker/studio-undo.png)](studio17/with-worker/studio-undo.png) | [![The local story model picked a small gesture while the host tracked the performance](studio17/with-worker/studio-lantern.png)](studio17/with-worker/studio-lantern.png) |
| The rehearsal leaves device volume alone. [See a change before confirmation](studio17/with-worker/studio-mixing.png) | The actor can gesture or stay still. [See the shop without the story worker](studio17/no-worker/studio-lantern.png) |

Both images are from a Windows playtest. The source build omits external story models. Optional setup is below.

## Move the first read to the loading screen

After loading the model and before accepting input, warm the same `model` once. In C#, call [`ReaderWarmup.Run(model)`](Developer/DevKit/CSharp/Runtime/ReaderWarmup.cs). In Godot, call [`preload("res://addons/gamecue_reader/reader_warmup.gd").run(model)`](Developer/DevKit/Godot/addons/gamecue_reader/reader_warmup.gd). Keep input disabled if it returns `false`. The helper uses disposable observations and a private ledger.

To keep a loading screen responsive, choose [background loading in Unity](Developer/startup/README.md) or [a step per frame in Godot](Developer/prelude/README.md) in place of the one-shot call. Measure startup, the first player input and steady reads separately. Use the [32-line comparison](TESTING.md) as a reference, then set a budget on your target device.

## Check your own scene for unintended actions

Replace `worlds` in the [sample catalog](Developer/field/collection.json) with the objects, actions and aliases available to this character. Save it as `room.json` at the repository root. You can also export just `worlds`. The tool generates the cases. Start with `--require-coverage` to see which contrasts your scene supports.

```sh
python -X utf8 -I -B -S .artifacts/edge10/role_check.py --scene room.json --out .artifacts/room-report.json --require-coverage
```

Imagine a player asking to rotate a piece of mica. Only the fluorite next to it can turn. The character should hold or ask for clarification and leave both alone. The probe changes list order, removes targets and tests withdrawals and stale approvals. Inspect skipped cases, then [try phrases your players use](Developer/ROLES.md). Generated contrasts can catch wiring and authorization errors. Measure performance on unfamiliar speakers separately.

## What the reader can know

Provide only the actor's observations. The reader binds words to the current catalog and treats an ordinal as a position in the **spoken** list. A quotation alone cannot grant permission. Object identity, availability, version and receipt validation remain host responsibilities. Cancelling pending work cannot undo an effect that was already committed.

In an embodied simulator, map the same contract to partial observations, action proposals and execution feedback. Test occlusion, timeouts, load and manual override in your own scenes. Physical actuators need independent interlocks.

The [lighthouse example](Developer/forecast/README.md) compares an external prediction with the next observation. An unexpected flash in the east can prompt a glance. If the evidence is ambiguous, it can request another observation without suggesting a direction. Only sectors visible on both sweeps compete. The adapter accepts compatible JEPA-style features. Its tests use synthetic vectors. No JEPA weights are supplied or evaluated.

## Request a second opinion

Stock Desk uses `CommandPort` and the local GC09 reader. Starting the [review broker](../docs/REVIEW.md) leaves that path unchanged. To request review, follow the [host example](../docs/COORDINATION.md). Its `ReviewCoordinator` uses a separate `LiveCommands` reader and accepts only its own current turn. With permission, send the current line and public choices through the broker to a local model, a LAN server or a configured online service. Discard late replies and require fresh player confirmation before the game acts.

## Try a different story model

On Windows x64, [prepare a story worker](Developer/autostory/README.md) with the matching runtime and adapter. In PowerShell set `$story` to the prepared `GameCueStory` folder and `$pin` to the SHA-256 of its **manifest** from your trusted build record. Use the original kit built above. From the repository root, choose a new output folder.

```powershell
python -X utf8 -I -B -S next/stage_story.py --kit .artifacts/edge10 --story $story --manifest-sha256 $pin --out .artifacts/story-demo
```

The [script](stage_story.py) verifies the worker folder, updates the executable digest in fresh sample copies and writes `binding.json`. It runs no inference. The examples are in `.artifacts/story-demo`. For either engine, keep `GameCueStory` beside the exported game executable.

- In **Godot**, import `Godot/project.godot` and press **F5**. Keep `GameCueStory` beside the `Godot` folder.
- In **Unity**, copy `CSharp` into `Assets` and `GameCueStory` beside `Assets`. Follow the [Lantern Lane setup](Developer/DevKit/acting_unity/README.md).
- To run **The Third Chime** with the staged worker, set `$godot` to the Godot 4.8 console executable and run these commands from the repository root.

```powershell
$worker = (Resolve-Path -LiteralPath .artifacts/story-demo/GameCueStory).Path
& $godot --path .artifacts/story-demo/ThirdChime -- "--story=$worker"
```

Created by LSM. Godot publisher Ehu Dynamics. [Apache-2.0](../LICENSE). AI assisted with test design and optimization, synthetic dialogue, figures, documentation and parts of the code.

For a live “which one?” menu, [the separate reference adapter](advice/README.md) can highlight one row. It is off by default. The player still selects and confirms.
