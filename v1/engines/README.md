# GameCue AI 1.0.0-rc.1 in your project

[简体中文](README.zh-CN.md)

Choose one engine package and import it in a disposable project first. Back up an existing integration. A project should have a single copy of the reader, resources and `LSM.GameAI` assembly. The game does not need a Python installation or a network connection for the included command model.

## Godot 4.8

- For an example, extract the ZIP with **Example** in the name, import `project.godot` and press F5. To try Stock Desk, open `samples/gamecue_desk.tscn` and press F6.
- For your game, copy both folders under `addons` from the smaller ZIP. No autoload or editor plugin is required. Keep your existing `project.godot`. Include `addons/gamecue_reader/speech.bin` in the non-resource export filter.
- On input onset call `port.begin(tick)`. Pass that same draft to `port.submit(draft, text, tick)`. To revisit a preview use `port.revisit_previous(tick)`. The new view still requires confirmation.

## Unity 2022.3

1. Store the `.tgz` outside Assets. Open Package Manager and use **+ → Add package from tarball**.
2. Import **GameCue scenes** under Samples. In an empty scene, add **GameCue → Stock Desk** to a GameObject and enter Play Mode. Assign a font with the necessary glyphs for Chinese. Keep a single `GameCueLab` resource.
3. Reference `LSM.GameAI` from your own assembly definition. Pass the draft from `port.Begin(tick)` to `port.Submit(draft, text, tick)`. Request a fresh earlier preview with `port.RevisitPrevious(tick)`.

## First acceptance test

At Stock Desk say “Label the spool rack.” Hide the rack and check that the spool stays untouched. Reveal the rack, request a preview and confirm step one. Press Esc. Step two must not apply the old action. Start again and complete both steps. Only the rack should change, once. Repeat with two objects in your game and test the exported build.

The desk is a small teaching scene. The host owns perception, clock, permission, physics and the final write. `DialoguePort` remembers two follow-ups by default. The limit is configurable from 2 to 16. A bare undo cancels a pending request. Undo of an applied effect is a host operation.

The runtime includes `GesturePerformance` for optional acting, `TideProbe` and `ObservationForecast` for partial observations. Use the matching Developer kit for the chime demo, authoring tools, local model planning and skills. These engine packages include no generative weights, model service or credentials.

By LSM. AI assisted with test design and optimization, figures, documentation and parts of the implementation.
