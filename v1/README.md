# GameCue AI 1.0.0

[简体中文](README.zh-CN.md) · [Engine setup](engines/README.md) · [First unseen scenes](evidence/4ab/charts/INDEX.md) · [Protocol](assessment/PROTOCOL.md)

Handle a change of mind while a player is still speaking. A small on-device reader works with a list of things the character can perceive. The host checks permissions and commits the action. A slower model can review an optional gesture in the background. The games illustrate the interfaces. New levels, simulations and devices need their own evaluation.

**[Download the developer kit](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-developer.zip)** · [Windows x64 with tools](https://github.com/ehu66666y/gamecue-ai/releases/download/v1.0.0/GameCue-AI-1.0.0-developer-win-x64.zip) · [Player builds and all downloads](https://github.com/ehu66666y/gamecue-ai/releases/tag/v1.0.0)

## Pick a starting point

- Read the [engine guide](engines/README.md) for Godot or Unity. Revoke the old ticket on input onset, preview the new request on submission and check authority again on confirmation.
- For a coding agent, extract either kit and give it the complete `Developer` directory. Start with `skills/gamecue-field/SKILL.md` for integration and replay, `skills/gamecue-models/SKILL.md` for model changes, or `skills/gamecue-acting/SKILL.md` for optional character gestures.
- For local conversion, use the Windows x64 kit. Supply your own authorized models under `Models` and run `swap.cmd` to see the plan. [Four fixed model trials](evidence/model-swap/README.md)
- For accuracy, read the [1.0.0 replay report](release/README.md). Both earlier candidates failed their blind trials. The release revisits those known sets and exceeds the latency budget on some panels. A new independent blind trial is pending.

## Build from source

Run these commands from the repository root with Python 3.11+ and .NET 10. Each output path must be new. The first step rebuilds the embedded reader from repository data without downloading weights.

```powershell
python -I -B -S -X utf8 v1/build.py --out .artifacts/Developer
python -I -B -S -X utf8 v1/check_kit.py --developer .artifacts/Developer --dotnet
python -I -B -S -X utf8 v1/export.py --developer .artifacts/Developer --out .artifacts/packs --smoke
```

Open `GUIDE.md` inside the generated kit. For the Windows build with native tools, see the [worker build](worker/README.md) and `v1/export.py --help`.

| Task | Start here |
|---|---|
| Change a request, revisit the previous choice or cancel pending work | [Dialogue sessions](sessions/overlay/sessions/README.md) |
| Inspect which artifacts a new model invalidates | [Offline model plan](adaptation/overlay/SWAP.md) |
| Let the plot influence a gesture and remember what was rendered | [Performance](performance/overlay/performance/README.md) |
| Try The Third Chime on an offline Windows PC | [Player export and test](chime/README.md) · [Native worker](worker/README.md) |
| Limit candidates in a large world and test occlusion, collisions and removal | [Density tests](density/README.md) |
| Recalculate the trial and inspect the first attempts | [Independent checks](assessment/README.md) · [Raw study](evidence/4ab/study/REPORT.md) |

Assemble the overlays first. Their internal links resolve relative to the generated kit. LSM is the author. AI assisted with test design, synthetic dialogue, parts of the code, figures and documentation. The code is [Apache-2.0](../LICENSE). Separately packaged engines and models retain their own notices.
