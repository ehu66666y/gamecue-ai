# GameCue AI

[简体中文](README.zh-CN.md) · [v1.0.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v1.0.0) · [![Build and verify](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) · [Apache-2.0](LICENSE) · [LSM](https://github.com/ehu66666y)

GameCue AI helps **games and embodied AI simulations** turn player requests into low-latency, on-device action previews. “Get the red cup. Wait, the blue one.” The first preview expires as the player starts speaking again. If the blue cup is missing, the host can ask for clarification. It still owns perception, permission and execution.

## Try 1.0

**[Play The Third Chime offline](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCueAI-1.0.0-ThirdChime-Windows-x64-Local.zip)** · [With bundled Qwen](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCueAI-1.0.0-ThirdChime-Windows-x64-Story.zip) · [Godot example](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-Godot-Example-1.0.0.zip) · [Unity package](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/com.lsm.gameai-1.0.0.tgz) · [All downloads](https://github.com/ehu66666y/gamecue-ai/releases/tag/v1.0.0)

Extract either Windows x64 ZIP and start `ThirdChime.exe`. Press **M** for English and **Space** to start. Watch the counter clerk's hand as she speaks. Press **H** to occupy it, then **1** to repeat a line. The Story edition lets a local CPU model review optional gestures in the background. [Controls](v1/chime/PLAY.md)

| I want to… | Start here |
|---|---|
| Connect a game | [Godot 4.8 add-on](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-Godot-1.0.0.zip) · [Unity 2022.3 and Godot guide](v1/engines/README.md) · [Dialogue sessions](v1/sessions/overlay/sessions/README.md) |
| Give my coding agent the integration steps | [Developer kit with three Skills](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-developer.zip) · [How to pick a Skill](v1/README.md) |
| Replace a local model | [Windows x64 developer kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-developer-win-x64.zip) · [Reuse and retraining](v1/adaptation/overlay/SWAP.md) · [Four-model trial](v1/evidence/model-swap/README.md) |
| Simulate a character with a partial view | [Perception and host authority](docs/EMBODIED.md) · [Dense scenes](v1/density/README.md) · [Gesture memory](v1/evidence/acting/EPISODES.md) |
| Check the measurements | [Report and charts](v1/release/README.md) · [Offline evidence](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-evidence.zip) · [SHA-256](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/SHA256SUMS.txt) |

The samples isolate small decisions. Test the object density, interruptions and visibility rules of your own world. For physical hardware, keep an independent controller responsible for motion limits and stopping.

## How often did it get the last request right?

Version 1.0.0 matched **1,388/1,408 (98.58%)** synthetic conversations on two sets used during development. It recognized 224/224 cancellations, with zero wrong previews or unintended simulated writes. On first exposure to the same sets, two earlier candidates scored 657/704 and 609/704. No fresh blind study has run on 1.0.0.

**Keep confirmation enabled.** A zero count on these cases cannot establish safety on new scenes. Some Godot runs exceeded our 1 ms P95 target. [Test protocol](v1/assessment/PROTOCOL.md) · [Prior release 0.9.7](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7)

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
