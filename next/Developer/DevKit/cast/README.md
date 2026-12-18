# Two speakers, one story model

[简体中文](README.zh-CN.md)

Ling explains what she found in the bell. Mei welcomes a visitor. Both lines can begin immediately. One local CPU worker considers each speaker’s scene, plot, tone, traits and recent habits. Each character has a separate 141-byte gesture model instance shaping a possible index lift. The host can veto the movement at any time.

## Bind two hands in Godot 4.8

1. Copy the kit’s `Godot/addons` and `Godot/samples/cast_host.gd` into your project. From source, put `story_cast.gd`, `story_advisor.gd`, `story_worker.gd`, `gesture_player.gd` and `gesture_weights.gd` together in `res://addons/gamecue_reader/`. Copy `sample/cast_host.gd` to `res://samples/`.
2. On Windows x64, place the matching trusted `GameCueStory` folder beside `project.godot` in the editor or beside your exported executable. Keep its assets and licenses together. The script pins the worker executable’s SHA-256. The sample cannot authorize a gesture when that worker is missing or mismatched.
3. Add a Node named `CastHost` under your dialogue controller and attach `cast_host.gd`. Assign **Ling Index** and **Mei Index** to dedicated Node2D pivots at the base of each character’s index finger. Parent your finger artwork to each pivot. Set **Lift Degrees** to match your rig. Keep other animation curves off those pivots. The sample supplies the controller and expects your character art.
4. Set the world and save slot before the node enters the tree. Try this callback wiring on the parent. Start voice and subtitles independently. Each end callback receives the original handle returned for its own line.

```gdscript
extends Node

const Host := preload("res://samples/cast_host.gd")
@onready var stage: Host = $CastHost

func explain_bell() -> RefCounted:
    return stage.speak("ling", "shop", "lost_property", "explain", "emphatic",
        [0.87, 0.4, 0.14, 0.68, 0.82])

func greet_visitor() -> RefCounted:
    return stage.speak("mei", "shop", "first_visit", "welcome", "calm",
        [0.38, 0.43, 0.35, 0.12, 0.55])

func line_ended(speaker: String, handle: RefCounted) -> void:
    stage.end_line(speaker, handle)
```

The controls are emphasis, pace, fatigue, familiarity and energy, each from 0 to 1. A null handle means no optional work was scheduled. Inspect `stage.cast.error`, `stage.actor("ling").status`, `stage.cast.position(stage.actor("ling"))` and `stage.actor("ling").reply_ms` for diagnostics. Reply time excludes queue wait.

- Call `stage.interrupt("ling")` to skip a line. Use `stage.set_allowed("ling", false)` for a cutscene. Restoring permission requires a new line. Pause, focus loss and removal cut work. When the channel is released, the old angle returns only if the last written value is still present.
- Save the nonempty string from `stage.export_memory("ling")` intact in the actor’s protected save record. Load with `stage.import_memory("ling", saved)`. These calls interrupt that actor. A failed import blocks advice until a valid reload or explicit `stage.clear_memory("ling")`. A different world, slot or actor needs its own registration.
- Register another speaker with `stage.bind_actor("jin", pivot, ["reserved"])`. Call `stage.unbind_actor("jin")` before the character leaves. Other speakers continue. The host closes its worker on exit. Keep the host above replaceable scenes if the model should stay warm.

## Use a custom rig

Load `res://addons/gamecue_reader/story_cast.gd` and create one instance per model. Call `start()` once or `start_provider(callback)` for a stateless bounded worker callback. Only the host thread calls the cast. Use `add_actor(world, save, speaker, traits)` and retain each returned actor. Scope IDs allow 1–64 ASCII letters, digits, periods, underscores or hyphens. Story markers and up to eight unique traits allow 1–32. Never put transcripts or personal data in markers.

Call `speak(actor, now_ms, speaker, scene, plot, beat, tone, delivery)` on a transition. Optional trailing arguments are permission, duration, accent, expiry and an observed event marker. Defaults are true, 4100 ms, 910 ms, 2350 ms and an empty observation. Pass scaled monotonic game milliseconds and fresh permission to `tick(actor, now_ms, allowed)` every frame. Write that returned weight to one dedicated channel, including the final zero. Call `confirm_visible(actor, handle, now_ms, allowed)` only when the renderer contributes the sampled pose. Use that frame’s clock. The sample checks a draw notification, the current angle and the pivot’s viewport position. Occlusion and pixel coverage require your own visibility test.

At most eight requests can be queued, including one running. A new line cancels its actor’s previous work and joins the tail if eligible. The advisor’s 500 ms request gap, 1800 ms decision gap and 18 second repeat guard still apply. A full queue returns `queue_full` without retry. The first eligible actor can submit only on its own tick. Game and wall time both limit the request, including time in the queue. Early answers wait for the accent. Only a confirmed lift enters played history. A valid choice of stillness records an abstention.

Use `remove_actor(actor)` for a departing speaker and `close()` once at final host teardown. Close invalidates all handles, stops the worker and joins its thread. A closed cast cannot restart. A custom provider must bound its own I/O and honor cancellation.

## Offline check

From this directory, use Python 3.10+ with `$engine` pointing to an installed Godot 4.8 console executable and `$worker` pointing to the trusted sidecar folder.

```powershell
python -I -B -S check.py --engine $engine --worker $worker --out cast-audit
```

Use a fresh output directory. Omit `--worker` for deterministic provider tests alone. Use `--kit <Godot directory>` to audit an assembled kit or `--scratch <existing directory>` to choose a temporary parent. The full check runs two Polygon2D pivots in a headless SceneTree with one real CPU worker. It checks drawn and offscreen poses, interruptions, swapped callbacks, cooldowns, save isolation, queue limits and a surviving actor after removal. No screenshot, visual quality assessment or exported build is claimed.
