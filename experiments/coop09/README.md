# GameCue AI · 0.9 cooperation lab

[简体中文](README.zh-CN.md) · [Stable v0.8.0](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0) · [Integration Skill](../../skills/gamecue-integrate/SKILL.md) · [Model review Skill](../../skills/gamecue-review/SKILL.md)

Two companions want the same fruit. One saw it. The other heard a rustle. Who can suggest picking it? Who gets to start? What happens if the player changes their mind?

**Glasshouse is a deliberately simple teaching game.** With two viewpoints and one shared goal you can see how the pieces fit. Use the clue journal, observation scheduler, claim board or offline reader separately. Larger studies and known failures follow below. The 0.9 experiment has yet to meet the published language criteria.

[![Two views of the glasshouse bench with a request ready for review. Open the controls.](images/en-preview.png)](glasshouse/README.md)

## Start here

| Goal | Try this |
| --- | --- |
| Interrupt an action | [Open Glasshouse](glasshouse/README.md). Press H to share a hint, B to lift the blind, V to preview and C to confirm. Press Esc before the basket arrives. Z switches languages. |
| Bring your own objects and lines | [Build the offline kit](kit/README.md). Edit one JSON file and check intent, target, cancellation and latency in .NET, Godot or Unity Mono. |
| Coordinate actors | A [clue](evidence/README.md) tells someone where to look. An [observation budget](budget/README.md) schedules the look. A [claim](claims/README.md) allows one actor to proceed. |
| Ask a stronger model | The stable [review interface](../../skills/gamecue-review/SKILL.md) covers local, LAN and compatible hosted endpoints. It is off by default. The game requires no model and the timings below exclude LLM calls. |

Run from the repository root. The first command exports a standalone kit. The second uses an installed Godot 4.8 console executable, checks the teaching scene and creates an editable project in `.artifacts/coop09-glasshouse/project`.

```powershell
python -I -B -S experiments/coop09/kit/build.py --out .artifacts/reader-lab
python -B experiments/coop09/glasshouse_demo.py --engine $engine --check
```

## What changes at scale?

[![Taking the first six items out of 128 loses targets. The active tool preserves the original answers.](density/tools.svg)](density/README.md)

| Question | Observed result and limits |
| --- | --- |
| What if the room contains other tools? | [Scope by permissions](density/README.md). With 128 items and 4,096 public terms, Godot Ask P95 went from 4.442 to 0.833 ms. When all 122 extras also supported the active verbs it reached 4.267 ms. A first-six cutoff lost most valid requests. |
| What if two objects look identical? | [Competing items](density/RIVALS.md). When twins differed only in internal ID all three runtimes withheld previews. Give the user a way to disambiguate. |
| Can a blocked observer still act? | [Godot 3D packing loft](visibility/README.md). Across 256 simulated observers in batches, 2,414 of 25,686 rays were blocked and 926 writes passed validation. The checker detected five injected faults. |
| What if many records change? | [Manifest test](crowd/README.md). 65,536 changes and 256 desks with 2–8 local entries each. Seventeen acknowledgements were lost. No stale or duplicate mark was observed. |
| What if everyone needs another look? | [Six-tick scheduler](budget/bursts/README.md). All 1,984 active requests met their deadline. Godot P99 fell from 24.828 to 4.174 ms while P95 rose from 2.114 to 3.598 ms. Peak work was 43 looks per tick. |

## Check interpretation and execution separately

[Three transfer studies](routing/README.md) introduce different fictional worlds in English and Chinese. In the last [J study](reference/holdout/README.md), **233 of 256 first responses were exact (91.0%)**, below the 244 required. The reader recognized all 32 stops and also stopped twice in error. It got 127 of 129 previews right, picked one wrong target and read one statement as an instruction. The language trials executed no actions.

The two int8 classifiers occupy 149,022 bytes together. Local J P95 was 0.232 ms in .NET, 1.068 ms in Godot and 0.417 ms in Unity Mono. [First-use measurements](kit/startup/README.md) report loading separately. Check the [simulation commands](CHECKS.md) and [miss ledger](reference/holdout/misses.csv). CI checks reproducibility. Use `verify_reader.py --require-qualification` to enforce the J thresholds separately.

## Embodied AI simulations

A simulated agent must act on partial observations, distinguish sightings from hints and handle disappearance, stale evidence, cancellation and unknown outcomes. [Embodied AI work](../../docs/EMBODIED.md) could branch into sensor replay, simulator adapters and read-only observation. These tests run in software. Physical equipment requires host-owned sensing, motion planning, independent stopping and safety constraints. Mobile devices, physical robots, Unity Play Mode and IL2CPP remain untested here.

Created by [LSM](https://github.com/ehu66666y) · [Apache-2.0](../../LICENSE) · AI assisted with test workflow optimization, artwork, portions of the code, synthetic cases and review. The sample distribution does not represent live players.
