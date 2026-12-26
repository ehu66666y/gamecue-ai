# GameCue AI developer guide

[简体中文](GUIDE.zh-CN.md) · [Example index](README.md) · Agent skills for [commands](skills/gamecue-field/SKILL.md), [model swaps](skills/gamecue-models/SKILL.md) and [acting](skills/gamecue-acting/SKILL.md)

Start by turning an input into a preview the player can retract. Then decide whether the speaker should move a hand during this line. Either path works on its own. A slow background decision must never delay input, speech or physics.

| Try this | Entry point | First failure to simulate |
| --- | --- | --- |
| A player changes their mind | [Continuous sessions](sessions/README.md) | Replace an object with a namesake. The old button must do nothing. |
| A character occasionally raises a finger | [The Third Chime](performance/README.md) | Occupy the hand mid-gesture. The pose weight returns to zero while speech continues. |
| Use an existing small model | [Swap planner](SWAP.md) | Submit the same weights twice. Existing vectors should be reused. |
| Act on incomplete observations | [Attention](DevKit/attention/README.md) · [Latent prediction](latent/README.md) | Withhold the current state of an occluded object. |
| Validate a game | [World replay](field/README.md) | Revoke a permission. Require zero unauthorized writes. |

## Try one scene and then your own

1. Keep an untouched developer kit. From `Developer` run `python -I -B -S sessions/check.py` with Python 3.11+ and .NET 10 SDK. This checks the SDK manifest and replays complete sequences of input, confirmation and cancellation. Keep generated files outside the SDK.
2. In **Godot 4.8**, copy `DevKit/Godot` and import the copy. Press F5 to enter the lost property shop. In **Unity 2022.3**, [import the runtime and resources](DevKit/START.md). Avoid duplicate scripts if you installed a separate engine package.
3. Give every interactive object an ID, generation, tags, local aliases and current verbs. Reuse stable verb IDs such as `take` across levels. The host refreshes position, perception, locks and permissions each turn. A new map usually needs an updated object catalog before it needs any new training.
4. Try “get the red cup… never mind” and “get the red cup, make that the blue one”. Remove the blue cup and repeat the second request. Only ever accept a target that is still available and still requested. Ask again if context is missing. Measure wrong targets, misses, cancellations and time separately in your own levels.
5. Pass a background reviewer only a short list of possible choices and events the character knows about. If it replies too late, skip the optional gesture. Isolate memory by world, save and actor. Record a gesture only after the host verifies visibility. The sample provides replaceable pose weights. The engine owns bones, collision and inverse kinematics.

### When the player describes an effect

Give one operation the public names “reverse” and “run backwards”, and a different operation “loop” and “repeat”. On a named route, “run the cliff path from the end back to the start” can then preview the former. “Make the cliff path start over each time it finishes” can preview the latter. A single restart gives no evidence of an indefinite cycle.

The other supported effects concern listening. For example, pair “mute” with “cut the audio”, or “solo” with “let me hear only”. A lone alias, a pair split across operations or one operation covering conflicting effects blocks this inference. It applies only to a standalone turn with no active offer. Register truthful public names and recheck generation and permissions on confirmation. The reader cannot start a repeating animation or change the mix by itself.

## What a model change touches

The full Windows x64 developer kit includes offline tools. Place trusted weights in `Models`. Double-click `swap.cmd` to inspect the plan, or use these commands from the same folder.

```powershell
python -I -B -S swap.py
python -I -B -S swap.py --apply
python -I -B -S swap.py --verify
```

Planning leaves the active pointer alone. The adapter checks encoders, command heads, motion heads and the story model separately. A different feature space requires fresh vectors and affected task heads even at the same width. Changing validation data alone can trigger just validation. Sample recipes check the pipeline. Use your events, lines and independent test set before shipping. See [supported formats and recovery](SWAP.md).

## Where the evidence stops

The shop, mixer and chime scenes isolate small examples. For larger worlds and embodied simulations, narrow the candidate set with the engine's perception, occlusion and spatial queries. [Replay your own data](field/README.md) at different densities, with ambiguous names, late observations, cancellations and changed object generations. Inspect actual writes. A six-object result cannot predict accuracy at every scale. These checks do not cover physical robots, mobile hardware or a Unity standalone player. Real actuators require independent stops and limits.

Created by LSM. AI assisted with parts of the code, test design and optimization, figures and documentation. Synthetic conversations are tracked separately from human feedback.
