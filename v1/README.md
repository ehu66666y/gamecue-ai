# GameCue AI 1.0 development

[简体中文](README.zh-CN.md) · [Engine setup](engines/README.md) · [First unseen scenes](evidence/4ab/charts/INDEX.md) · [Protocol](assessment/PROTOCOL.md)

Handle a change of mind while a player is still speaking. A small on-device reader works with a list of things the character can perceive. The host checks permissions and commits the action. A slower model can review an optional gesture in the background. The games illustrate the interfaces. New levels, simulations and devices need their own evaluation.

**RC1 missed the release criteria.** Each runtime matched 657 of 704 synthetic turns across eight new scenes and caught 112 of 112 withdrawals. Five proposals were wrong. Keep explicit confirmation in place. The published download remains [0.9.7](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.9.7).

## Build from source

Run these commands from the repository root with Python 3.11+ and .NET 10. Each output path must be new. The first step rebuilds the embedded reader from repository data without downloading weights.

```powershell
python -I -B -S -X utf8 v1/build.py --out .artifacts/Developer
python -I -B -S -X utf8 v1/check_kit.py --developer .artifacts/Developer --dotnet
python -I -B -S -X utf8 v1/export.py --developer .artifacts/Developer --out .artifacts/packs --smoke
```

Start with `GUIDE.md` in the assembled kit. Point your assistant at `skills/gamecue-field/SKILL.md` for integration, `skills/gamecue-models/SKILL.md` for a model change or `skills/gamecue-acting/SKILL.md` for gestures. Keep the kit intact so the three skills can find their local references.

| Task | Start here |
|---|---|
| Change a request, revisit the previous choice or cancel pending work | [Dialogue sessions](sessions/overlay/sessions/README.md) |
| Inspect which artifacts a new model invalidates | [Offline model plan](adaptation/overlay/SWAP.md) |
| Let the plot influence a gesture and remember what was rendered | [Performance](performance/overlay/performance/README.md) |
| Try The Third Chime on an offline Windows PC | [Player export and test](chime/README.md) · [Native worker](worker/README.md) |
| Limit candidates in a large world and test occlusion, collisions and removal | [Density tests](density/README.md) |
| Recalculate the trial and inspect the first attempts | [Independent checks](assessment/README.md) · [Raw study](evidence/4ab/study/REPORT.md) |

Assemble the overlays first. Their internal links resolve relative to the generated kit. LSM is the author. AI assisted with test design, synthetic dialogue, parts of the code, figures and documentation. The code is [Apache-2.0](../LICENSE). Separately packaged engines and models retain their own notices.
