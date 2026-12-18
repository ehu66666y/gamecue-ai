# GameCue AI · 1.0 development kit

[简体中文](README.zh-CN.md) · [Integration skill](Developer/skills/gamecue-field/SKILL.md) · [Model skill](Developer/skills/gamecue-models/SKILL.md) · [Test record](TESTING.md) · [Stable SDK](../README.md)

> “Leave the harbor bell alone. Ring the other bell instead.”

The actor sees two bells. The new preview should name the reef bell, even when the harbor bell is closer. If the actor sees three bells with the same alias, ask which one. A later “No, cancel the whole order” retires the pending preview. Only the host may commit a change.

This is **Developer Preview 9**, built alongside [v0.9.5](../preview/README.md). Use a separate project to avoid duplicate assemblies and add-ons. Keep explicit confirmation enabled.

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

## What the reader can know

Provide only the actor's observations. The reader binds words to the current catalog and treats an ordinal as a position in the **spoken** list. A quotation alone cannot grant permission. Object identity, availability, version and receipt validation remain host responsibilities. Cancelling pending work cannot undo an effect that was already committed.

In an embodied simulator, map the same contract to partial observations, action proposals and execution feedback. Test occlusion, timeouts, load and manual override in your own scenes. Physical actuators need independent interlocks.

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
