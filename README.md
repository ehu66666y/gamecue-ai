# GameCue AI

[简体中文](README.zh-CN.md) · [v0.7.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.7.0) · [![Build and verify](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ehu66666y/gamecue-ai/actions/workflows/ci.yml) · [Apache-2.0](LICENSE) · [LSM](https://github.com/ehu66666y)

**[Play offline](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Playground-0.7.0.zip) · [Godot quick start](docs/GODOT-QUICKSTART.md) · [Unity quick start](packages/com.lsm.gameai/README.md) · [Agent integration Skill](skills/gamecue-integrate/SKILL.md) · [Embodied AI](docs/EMBODIED.md)**

[![GameCue AI · Offline dialogue and character habits](docs/brand/cover-en.jpg)](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Playground-0.7.0.zip)

“Bring me the umbrella closest to you.” A second later, “Actually, leave it.” Your companion should stop immediately. A model finishing in the background must never bring the old command back to life.

GameCue AI brings local inference to **games and embodied AI simulations**. The goal is a fast, accurate response on the device, even when a larger model takes time to answer. Handle clear requests, cancellations and permission checks locally. Ask a model for help when the evidence is thin. The host decides what the actor can observe, what it can do and whether it succeeded.

> **The games are deliberately small teaching examples.** The ferry teaches dialogue, the cabin teaches corrections and confirmation, and the market teaches crowd reactions. [Replay your own language and objects](docs/PLAYTEST.md) on your target hardware. These simulations do not establish the safety of physical equipment.

## Try it in your project

| Starting point | First step |
| --- | --- |
| Godot 4.8 | Install the [add-on](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Godot-Store-0.7.0.zip), enable GameCue AI, open `addons/gamecue_ai/examples/first_scene/first_scene.tscn` and press **F6**. Or open the [full example](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Godot-demo-0.7.0.zip) and press **F5**. |
| Unity 2022.3 | Install the [local tarball](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/com.lsm.gameai-0.7.0.tgz) in Package Manager. In an empty scene choose **Tools → GameCue AI → Studio → Create demo room in this scene**. For bundled inference use the [Windows x64 kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Unity-Windows-x64-0.7.0.zip). |
| Custom engine, .NET or simulator | [Connect one action](docs/COMMANDS.md). Register verbs and aliases, then supply what the actor can observe now. Rename, replace or spawn objects without retraining. [Run the warehouse inspection](examples/inspection/README.md). |
| Coding agent | Start with the [integration Skill](skills/gamecue-integrate/SKILL.md) or [Fit kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Fit-0.7.0.zip). Ask the agent to wire one character, one input and one reversible result. Test a correction, a scene change and a missing model. |

## How it works

- **Immediate decisions.** [LiveCommands](docs/COMMANDS.md) resolves spatial references, corrections and cancellations. Show a preview and recheck identity and access at confirmation and completion. [Character habits and gestures](docs/MOTION.md) can respond directly to game events.
- **Local specialists.** [Fit](docs/SPECIALIZATION.md) can quantize compatible GGUF encoders, train small int8 heads and compare one to five models. Pick a configuration by measuring errors, latency and size. Keep an authored fallback.
- **Selective review.** In 0.7, Rain House can ask local BGE and Qwen about a bounded set of choices. A general reviewer and partial observation support are on the [0.8 roadmap](docs/NEXT.md). Image and video generation adapters are off by default.

## What transferred to new scenes?

Four new settings supplied their own vocabulary. Godot and Unity Mono each matched **90.23%** of 256 held-out synthetic prompts in English and Chinese, short of the 95% goal. Of 132 action suggestions, 129 were right. Two were unsolicited and one picked the wrong object. This test ends at the proposal.

[![231/256 overall, 129/132 proposed actions correct, 129/144 requested actions found, 30/32 withdrawals recognized](docs/summary-07-en.svg)](benchmarks/TRANSFER07C.md)

The local parser took **0.595 ms and 0.654 ms at P95**, respectively. These timings exclude generation, rendering and physics. In a separate [16,384-object run](docs/scale-final.svg), eight actors processed sequentially with 128 local candidates each took **19.525 ms and 2.317 ms at P95**. Narrow the view first, keeping plausible alternatives together.

**[Test design and reproduction](docs/TESTING.md) · [Offline data, charts and verifiers](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-benchmarks-0.7.0.zip) · [Capabilities and limits](docs/REQUIREMENTS.md)**

## Downloads and feedback

On Windows x64, extract the archive and run `GameCueAI.exe`. Start with [Intent](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Windows-Intent-0.7.0.zip). For local decoder review choose [Review, four threads](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Windows-Review-0.7.0.zip) or [Review, eight threads](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/GameCueAI-Windows-Review-8T-0.7.0.zip). All three load their models with the game.

[All downloads](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.7.0) · [SHA-256](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.7.0/SHA256SUMS.txt) · [Changelog](CHANGELOG.md) · [Report a bug](https://github.com/ehu66666y/gamecue-ai/issues/new/choose) · [Discussions](https://github.com/ehu66666y/gamecue-ai/discussions) · [Contribute](CONTRIBUTING.md)

Created by **LSM**. Godot publisher **Ehu Dynamics**. I work on GameCue AI in my spare time and update it as often as I can. AI helped improve the tests, create illustrations and write parts of the code. [Credits](AUTHORS.md) · [Third-party terms](native/THIRD-PARTY.md)
