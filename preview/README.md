# GameCue AI 0.9.5 · Early test of 1.0

[简体中文](README.zh-CN.md) · [Results and known issues](TESTING.md) · [Model skill](Developer/skills/gamecue-models/SKILL.md) · [Integration skill](Developer/skills/gamecue-field/SKILL.md)

**This build is for early testing of 1.0 only. A more complete 1.0 release will follow.** [0.8.0 remains stable](../README.md). Keep the two sets of engine samples in separate projects.

| Download | First steps |
| --- | --- |
| [Offline player · Windows x64](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.5/GameCue-Studio-0.9.5-win-x64.zip) | Extract the entire archive and open `GameCueStudio.exe`. Press 1–4 to watch gestures in the shop. Press F2 for the mixer, change instruments mid-request and press Esc to interrupt. Includes Qwen2.5 0.5B for local cues. The executable is unsigned. |
| [Complete developer kit · Windows x64](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.5/GameCue-AI-0.9.5-developer-win-x64.zip) | Extract to a short writable path. With Python 3.11+ installed, place trusted single-file models in `Developer/Models` and run `adapt.cmd`. Inspect the report before copying candidate files to a test project. [Model types and reuse](Developer/ADAPT.md) |
| [Portable developer kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.5/GameCue-AI-0.9.5-devkit.zip) | Includes GameCue command and gesture data. Native tools and general-purpose models are separate. Import `Developer/DevKit/Godot/project.godot` into Godot 4.8 or copy `DevKit/CSharp` into an empty Unity 2022.3 project under `Assets`. [Examples](Developer/DevKit/README.md) |
| [Standalone report and raw data](https://github.com/ehu66666y/gamecue-ai/releases/download/v0.9.5/GameCue-AI-0.9.5-evidence.zip) | Extract and open `REPORT.html`. Select G and H for errors and latency on this reader. Earlier rounds used earlier implementations. |

The encoder starts with a station example. Use your own `Project/recipe.json` and examples for a real game. Unchanged content can reuse cached work. A validation-only edit needs no new fit. The tool stages files without modifying the game. Command and gesture checks need the .NET 10 SDK.

## Build from source

Run in the repository root with an unused output path. The build regenerates the tiny command head from public examples and verifies the runtime hashes without downloading weights.

```powershell
python -I -B -S preview/build.py --out .artifacts/preview095
python -I -B -S .artifacts/preview095/DevKit/run.py --check
```

These small demos teach integration. Require player confirmation and check current state before any effect. In [Issues](https://github.com/ehu66666y/gamecue-ai/issues) include 0.9.5, platform, minimal reproduction, expected and actual behavior. Omit private conversations, saves, keys and models.

LSM · Ehu Dynamics · [Apache-2.0](../LICENSE) · [AI assistance](../AUTHORS.md)
