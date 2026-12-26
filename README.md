# GameCue AI

[简体中文](README.zh-CN.md) · [v0.9.7](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7) · [![Build and verify](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) · [Apache-2.0](LICENSE) · [LSM](https://github.com/ehu66666y) · [1.0 development and results](v1/README.md)

GameCue AI helps **games and embodied AI simulations** respond quickly and accurately on the device. A character can work with a partial view, ask for help from a stronger model and still stop the moment the player takes over. The host owns observations, permissions and the final effect.

## Start with 0.9.7

[Offline Windows player](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-Studio-0.9.7-win-x64.zip) · [Godot add-on](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-Godot-0.9.7.zip) · [Godot project](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-Godot-Example-0.9.7.zip) · [Unity package](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/com.lsm.gameai-0.9.7.tgz) · [All downloads](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7)

**Try changing your mind.** Extract the Windows player, open `GameCueStudio.exe` and press **F2** for the mixer. Ask to turn the piano up, then down, then switch to the drums. Check the proposed action and object. Cancel and see whether the volume stays put. Open `TheThirdChime.exe` to see how a story beat, recent gestures and a local model influence a character’s next movement. Both scenes are small teaching examples.

| Goal | Start here |
| --- | --- |
| Add it to a game | [Engine installation](next/engines/README.md) · [Developer guide](next/README.md) · [Portable kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-AI-0.9.7-devkit.zip) · [Full Windows kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-AI-0.9.7-developer-win-x64.zip) |
| Work with a coding agent | [Integration skill](next/Developer/skills/gamecue-field/SKILL.md) · [Model swap skill](next/Developer/skills/gamecue-models/SKILL.md) · [Model review skill](skills/gamecue-review/SKILL.md) |
| Prototype embodied AI | [Partial observations and authority](docs/EMBODIED.md) · [Predicted state](next/Developer/forecast/README.md) · [Gesture history](next/Developer/habits/retention/README.md) |
| Check a deployment | [Test your scene](next/Developer/field/README.md) · [Measurements](next/release/README.md) · [Offline charts and data](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-AI-0.9.7-evidence.zip) · [Checksums](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/SHA256SUMS.txt) |

**Keep player confirmation enabled.** The first blind run matched 656/704. After the repairs, 0.9.7 matched **676/704** on the same cases and recognized **112/112** withdrawals. We saw no wrong proposals in this replay and 26 missed actions. This does not estimate accuracy in a new game. The host rechecks the scene, permissions and result.

The [optional research archive](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-AI-0.9.7-research.zip) contains offline integer voting and gesture ranking experiments with no execution authority. The root SDK preserves 0.8.0 compatibility. Build 0.9.7 from `next/` and keep the two SDKs in separate projects.

<details>
<summary>0.8 compatibility, Rain Shelter, the ferry and earlier measurements</summary>

[Compatibility archive](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.7/GameCue-AI-0.9.7-compatibility.zip) · [Original release](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0)

[![A bell rings behind the blind. Mei has no visible target yet. Open the Rain Shelter guide.](docs/brand/shelter-en.png)](docs/LOOKOUT.md)

**Try Rain Shelter.** Extract the [offline playground](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Playground-0.8.0.zip), open `index.html` and choose **Rain Shelter**. You can see the red umbrella. Mei can't. Press **W** to lift the blind, **P** to preview and **C** to confirm. Try **Esc** before she opens it.

> **The games are deliberately simple teaching examples.** Rain Shelter demonstrates sight, sound and permission using engine rules alone. Its results cannot predict the behavior of a complex game, a new model or a physical device. [Test your own workload](docs/WORLDCHECK.md).

## Bring one interaction into your world

| Start with | Try this |
| --- | --- |
| Godot 4.8 | Enable the [add-on](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Godot-Store-0.8.0.zip) and run `addons/gamecue_ai/examples/first_scene/first_scene.tscn` with **F6**. For Rain Shelter, open the [full project](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Godot-demo-0.8.0.zip) with **F5**. |
| Unity 2022.3 | Install the [local tarball](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/com.lsm.gameai-0.8.0.tgz). In an empty test project choose **Tools → GameCue AI → Studio → Open Rain Shelter** and press **Play**. [Scene guide](docs/UNITY_RAIN_SHELTER.md) · [Windows model kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Unity-Windows-x64-0.8.0.zip) |
| .NET or a simulator | [Register a verb](docs/COMMANDS.md) and pass two permitted objects. Replace one after a preview. [Run a warehouse inspection](examples/inspection/README.md) to see why the old confirmation must expire. |
| Coding agent | Give the [integration Skill](skills/gamecue-integrate/SKILL.md) one actor, one reversible action and an interruption case. Use the [review Skill](skills/gamecue-review/SKILL.md) to add a second opinion. |

## Decide how much inference to use

- **Per actor.** [Perception](docs/PERCEPTION.md) separates current sight from sound and memory. Stop and manual control stay local. [Gestures](docs/MOTION.md) can run from events without asking a language model on every frame.
- **On device.** [Fit](docs/SPECIALIZATION.md) quantizes supported GGUF encoders, trains small int8 heads and compares up to five models. Measure useful corrections, new errors and time spent waiting.
- **On demand.** [Coordinate a review](docs/COORDINATION.md) with a local GGUF model, a private server or a compatible hosted API. Review is off by default. A reply can suggest a preview, ask or decline. The host checks the latest observation again. [Compare reviewers offline](docs/REVIEW-QUALIFY.md).

## What transferred?

In four unfamiliar scenes, both engines matched **218/256** first responses, down from 221 on 0.7. All 32 cancellations were recognized. Unwanted previews fell from six to three. This synthetic test stops at the proposal.

[![85.2% overall. Correct on 124 of 127 proposals and 124 of 144 requested actions.](benchmarks/digest08/commands-en.svg)](docs/TESTING.md#edge)

P95 for the local parser alone was **0.695 ms in Godot and 1.475 ms in Unity Mono**. A separate [six-world challenge](benchmarks/digest08/context-en.svg) reached **106/192** with BGE and scene attributes. [Dense batches](benchmarks/digest08/batches-en.svg) can exceed a frame. The 95% transfer target remains open.

**[Test design](docs/TESTING.md) · [Raw results and offline verifiers](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Edge-Study-0.8.0.zip) · [Capabilities and limits](docs/REQUIREMENTS.md) · [Roadmap](docs/NEXT.md)**

## Downloads and feedback

For bundled inference on Windows x64, extract [Intent](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Windows-Intent-0.8.0.zip), [Review](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Windows-Review-0.8.0.zip) or [Review 8T](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/GameCueAI-Windows-Review-8T-0.8.0.zip) and run `GameCueAI.exe`. Models start with the game. [Choose a package](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0) · [Checksums](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.8.0/SHA256SUMS.txt)

</details>

[Changelog](CHANGELOG.md) · [Report a bug](https://github.com/ehu66666y/gamecue-ai/issues/new/choose) · [Discussions](https://github.com/ehu66666y/gamecue-ai/discussions) · [Contribute](CONTRIBUTING.md)

Created by **LSM**. Godot publisher **Ehu Dynamics**. I work on GameCue AI in my spare time and update it as often as I can. AI helped improve the tests, create illustrations and write parts of the code. [Credits](AUTHORS.md) · [Third-party terms](native/THIRD-PARTY.md)
