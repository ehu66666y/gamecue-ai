# GameCue AI 0.9.7 · Developer kit

[Downloads and checksums](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7) · [Replays and changes](https://github.com/ehu66666y/gamecue-ai/blob/v0.9.7/next/release/README.md)

Show both the action and the target. After confirmation, the host still checks the object, permission and scene revision. Never wire a gesture, retrieval result or model suggestion directly to an actuator.


[Check your own scene](ROLES.md) · [Corrections and cancellations](ORDER.md) · [简体中文](README.zh-CN.md) · [Prepare a model](ADAPT.md) · [Model skill](skills/gamecue-models/SKILL.md) · [Browse by feature](DevKit/README.md) · [Integration skill](skills/gamecue-field/SKILL.md) · [Evaluate your own scenes](field/README.md) · [Test only the new model](REFERENCE.md) · [Check new vocabulary](CATALOG.md) · [Check edits and withdrawals](TURNS.md) · [Select targets in your own scene](BINDING.md) · [Test cancelled and unintended actions](SPEECH.md) · [Separate commands from comments](SCOPE.md) · [Save gesture history](habits/retention/README.md) · [Godot gestures](habits/play/README.md) · [Unity rig](habits/unity/README.md) · [Connect predicted features](forecast/README.md) · [Check five real encoder files](checks/GATE.md) · [Distinguish objects, parts and owners](parts/README.md) · [Choose when an actor might gesture](tendency/README.md) · [Highlight an option without choosing it](advice/README.md)

[Which suggestions should we inspect first?](review/README.md) Rank a sealed test capture locally. The tool returns row numbers only. It has no execution privileges.

Try [predicting an unexpected change from partial observations](latent/README.md) with four small offline models. The game decides whether to look again. Run `python -I -B -S latent/run.py --verify` from this directory.

**First local model swap**　Extract the full Windows x64 developer kit. With Python 3.11+ available, place trusted single-file models in `Models` and run `adapt.cmd`. Inspect the changes, then follow the [guide](ADAPT.md) to copy the candidate to a test project. Reader and motion checks also need the .NET 10 SDK. The smaller kit omits native tools. The sample labels test the pipeline until you supply your own examples.

A character can leave a line unaccented. [Teach gesture preferences](habits/studio/README.md) on one actor first. Save only completed gestures.

Keep the Unity loading screen responsive with [background startup](startup/README.md). Wait for the model before the first input. The measurements used Preview 6.

During loading, try the [sliced warmup](prelude/README.md). For an actor's habits, use [gesture direction](direction/README.md). Each is optional. The included measurements used Preview 5 and public examples.

## What are you bringing to the project?

| Starting point | First experiment |
| --- | --- |
| An existing character | Import a copy of `DevKit/Godot` into Godot 4.8 or use the runtime and one sample from `DevKit/CSharp` in Unity 2022.3. Try a reversible action at the [mixing desk](DevKit/mixing/README.md). |
| A different model | Use the [swap checklist](DevKit/SWAP.md) to test a local story endpoint or motion profile. The reader replay uses the shipped classifier. A custom classifier, retrieval encoder or external reviewer needs separate evaluation. |
| Local expressions and a new map | Adapt the [32 first turns](field/collection.json) or [87 exchanges](field/episodes.json). [Separate labels, inference and scoring](field/README.md) to test unfamiliar phrasing. |
| A character with a recurring mannerism | Open the [lantern shop](DevKit/acting/README.md). Try a manual performance, then opt in to background advice. Manage memory in your save separately from model weights. |

The small scenes explain how to wire the components. Measure quality in your own levels. Limit observations to what the actor can perceive, test ties, disappearance, occlusion and interruption, and measure the cost under load. Physical devices require independent controllers and safeguards.

Keep the original intact and give the editor a working copy. `SHA256SUMS.txt` covers this folder. `DevKit/SHA256SUMS.txt` covers just the SDK. This kit contains no generative model or API keys. The story probe sends test cues to a model service only when you explicitly select one.

LSM · Ehu Dynamics · [Apache-2.0](DevKit/LICENSE) · [Notices and AI assistance](DevKit/NOTICE)
