# Lantern Lane · The Third Chime

[简体中文](README.zh-CN.md) · [Habit profile](../studio/README.md) · [Save contract](../retention/README.md)

Ling heard the bell three times. You only shook it twice. Press **Space** to tell the story, one line at a time. Watch her right index finger and the entries on the paper ledger.

## Play offline

From this folder in the Developer package, use Python 3.10+ and an installed Godot 4.8 console executable. Set `$godot` to its full path. Choose a new directory. In a source checkout, add `--kit "path/to/DevKit"` to each Python command.

```powershell
$project = Join-Path $env:TEMP "GameCue-ThirdChime"
python -X utf8 -I -B -S build.py --out $project
& $godot --path $project
```

[build.py](build.py) copies an allowlist into an independent project with its own save directory. It keeps the original Lantern Lane artwork, Ling's articulated hand, the two model profiles and license notices. The scene uses system fonts and written dialogue. No install, download, server or model account is needed.

**M** switches between Chinese and English. Choose any line with **1–5** or a click. Let each line finish for this rehearsal.

| Line | Default offline rehearsal | What to watch |
| --- | --- | --- |
| 1 | Index lift | The larger of two lifts |
| 2 | No proposal | The call counter and history stay unchanged |
| 3 | Story declines | The call counter goes up and the visible line earns a Still entry |
| 4 | Small nod | Both hands stay on the counter |
| 5 | Softer lift | The same finger rig receives a smaller weight |

**Esc** cancels speech, outstanding work and the active pose. Try it before the accent, then during a visible lift. Only the latter leaves a lift in history. **R** resets this run without deleting the slot. After a reset, play line **1** three times, letting each finish. The profile suppresses a third consecutive lift. Rapid input can also hit the director's separate 1.8 s decision interval.

**S** saves the selected line and Ling's history together. **L** restores them at rest. Space continues with the following line. The call count and motion meter are local diagnostics. They are never loaded from disk.

## Let the local story model decide

The default provider is a **deterministic callback** on a background thread. It vetoes the offered gesture when the plot is `keep_hidden`. The habit scorer and motion model run in both modes. For a real second opinion on Windows x64, point explicitly to the matching trusted GameCueStory folder and wait for the ledger to show readiness.

```powershell
$worker = (Resolve-Path "C:\path\to\GameCueStory").Path
& $godot --path $project -- "--story=$worker"
```

Alternatively put the complete folder next to `project.godot` and use `-- --story`. The SDK verifies the worker executable against a pinned SHA-256. A missing worker or late reply leaves Ling at rest. The scene never substitutes the rehearsal provider for a requested model. Its decisions can differ from the table. These five authored lines test integration and do not measure acting quality.

## Adapt it

* [chime.gd](sample/chime.gd) owns one `GestureRetention` instance. Give each actor a stable world, slot and actor ID. Each new line gets a fresh revision. Pass bounded plot, beat and tone markers to `begin`. An empty proposal skips the worker. A permitted proposal offers one gesture for approval or veto. Advice never changes the dialogue or advances the story.
* Speech starts immediately. Poll through `tick`, hold early replies for the 790 ms accent and discard late work at 2,400 ms. Emphasis, pace, fatigue, familiarity and energy drive the embedded 141-byte motion model. The percentage is the highest sampled pose weight. Apply zero as well as positive values.
* [chime_actor.gd](sample/chime_actor.gd) routes a nod separately from the hand. The scene matches the drawn revision and sample after rendering before `confirm_visible`. A witnessed zero is resolved on the rendered speaking tick. Headless runs never earn visible receipts. If your game adds occlusion or cameras, use its own visibility checks here.
* [chime_slot.gd](sample/chime_slot.gd) stages and rereads a temporary file before replacing `user://ling.gchs`. A separate host checkpoint must match the actor snapshot. Loading validates a new actor before replacing live state. A damaged slot blocks replacement. Checksums detect damage, and the game owns authentication. Keep the profile and ordered catalog and moments stable. Include `samples/studio.gch` as a non-resource file if exporting.

## Verify the copy

Each run creates a fresh temporary project and isolates its save path. The second command opens an offscreen OpenGL window, checks the hand against the window behind it and records six viewport images at two sizes. Add `--worker $worker` for the real provider. Choose unused output directories.

```powershell
python -X utf8 -I -B -S check.py --engine $godot
python -X utf8 -I -B -S check.py --engine $godot --gui --out chime-render
```

The audit sends keyboard and mouse events, interrupts requests and poses, hides the actor, advances simulated idle time, checks a deadline, recreates the scene before loading, and rejects damaged or mismatched saves. See [audit.gd](audit.gd) for the assertions.
