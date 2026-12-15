# GameCue AI 0.9.5 · Early test of 1.0

**This is an early test build. A more complete 1.0 release will follow.** Use a test project and keep action confirmation enabled.

[简体中文](README.zh-CN.md) · [Try your own vocabulary](LESSON.md) · [Add the first scene](START.md) · [Swap a model](SWAP.md) · [Agent skill](../skills/gamecue-field/SKILL.md) · [Compare story models on the same gestures](BEATS.md) · [Prepare a model](../ADAPT.md)

Copy the `Godot` directory into your workspace. Import that copy's `project.godot` with Godot 4.8 and press F5. **F2** switches between the shop and the mixing desk. Windows players can also start the separate player build. Both scenes are small teaching examples. Measure your own game's accuracy on independent speech, geometry and vocabulary.

## Two independent paths

| Task | Entry | What to check |
| --- | --- | --- |
| Change the operation and then the object | [Night Mix](mixing/README.md) | Try “Turn up the piano”, “Turn it down”, then “The drums instead”. Only a pending preview to lower the drums should remain. |
| Withdraw or restore | [Receipts](reversible/README.md) | Before an effect, “never mind” retires the proposal. After an effect, “Undo the last change” opens a review. Restoration needs confirmation and unchanged state. |
| Let a character remember a habit | [Lantern Lane](acting/README.md) · [Unity](acting_unity/README.md) | Use 1–4, observe the lift or stillness and interrupt with Esc. S saves, L restores. |
| Author a gesture | [Story advice](story/README.md) · [Eight weeks](recollection/README.md) · [Fit a gesture](gesture/README.md) | Story markers inform the choice. A tiny local model shapes amplitude and timing. Record a visible receipt once. |
| Change the model or share a worker | [Bundled worker](stage/README.md) · [Local endpoint](local_story/README.md) · [Scheduling](cast/README.md) | Share compute while keeping interruption and memory local to each character. |
| Adapt to your scene | [References](reference/README.md) · [Walking and withdrawal](control/README.md) · [Limited perception](attention/README.md) | Remove the target and try an old button. The world must stay unchanged. |

Player commands can suggest a currently visible object. New input retires the previous handle immediately. Short-lived references expire. Separately, a background model uses authored story markers and gesture history. It cannot approve game commands, move a character or write a save. Dialogue starts even when the model is unavailable.

The kit contains small classifiers and gesture parameters. For story advice copy the entire `GameCueStory` directory from the matching Windows x64 player, or opt into a trusted local service. Space rehearses a gesture manually when neither is available. No automatic downloads. Use a clean Unity 2022.3 project for the C# samples.

Keep the original kit intact for auditing. Run `python -I -B -S turns/sequences.py --kit . --out check.json` here with Python 3.11+ and .NET 10. Add `--engine` and `--editor` for Godot 4.8 and the Unity 2022.3 compiler plus Mono. Keep proposal scores separate from confirmed effects. Replays do not add independent observations.

LSM · Ehu Dynamics · [Apache-2.0](LICENSE) · [Notice](NOTICE). AI assisted with test design and optimization, illustrations, documentation and some code.
