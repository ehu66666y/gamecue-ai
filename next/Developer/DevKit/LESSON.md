# Test your own scene and dialogue offline

[简体中文](LESSON.zh-CN.md) · [Editable example](lesson.json) · [Stable release](https://github.com/ehu66666y/gamecue-ai/releases/tag/v0.8.0)

[Observer hints and shared items](attention/README.md) · [Walking and withdrawal](control/README.md) · [Spatial references](reference/README.md)

**GameCue AI 1.0 · Development candidate**

Try [Rain Lane](demo/README.md) in Godot or Unity. Ask for the umbrella closest to **it**. Show one reference, then two, then move one before confirming. The [reference adapter](reference/README.md) distinguishes a missing reference from a tie. The [motion adapter](control/README.md) adds an interruptible simulated walk. Both reuse the offline reader and require host verification.

This reader handles some split verbs, spoken corrections and changes of control. Supply public labels and aliases, including a separate list of shared nicknames when needed. New input always invalidates a pending action. A phrase such as “don't stop” cannot silently resume a reservation. Use your own cases to decide what to enable.

A spool and a lantern sit on a desk. Someone says “Label the **spool rack**.” The character should ask for clarification until the rack is actually in view. Repeat the request once the rack arrives.

**This deliberately small teaching example** explains wiring, vocabulary and timing. Its 14 lines tell you nothing about accuracy on a new game. Ordinary replays only propose actions. They never confirm or change the world. The optional lifecycle tests use simulated in-memory effects.

## Run a lesson

With Python 3.11 or newer, build into a new folder from the repository root. If you already built or extracted the kit, go straight to its `DevKit` directory, beside `run.py`.

```powershell
python -X utf8 -I -B -S next/build.py --out .artifacts/reader-lab
Set-Location -LiteralPath .artifacts/reader-lab/DevKit
```

Choose an installed host below. Runs use disposable directories. The managed build uses local SDK packs with remote NuGet sources cleared.

```powershell
# .NET 10
python -I -B -S run.py
python -I -B -S run.py --prewarm
python -I -B -S run.py --text "Label the spool rack."
python -I -B -S run.py --text "Label the spool rack." --world open
python -I -B -S run.py --text "The lantern, please." --offer label

# Godot 4.8 alone
python -I -B -S run.py --engine $engine --skip-dotnet

# .NET 10, Godot 4.8 and Unity 2022.3 for Windows
python -I -B -S run.py --engine $engine --editor $editor --check --report first.json
```

Set `$engine` to the Godot console executable and `$editor` to Unity.exe. The Unity test uses its compiler and Mono only. Reports must use new filenames. They include row numbers, proposed IDs, reasons, timing and eligibility, without utterances. Temporary local files do contain the input. Use fictional data and keep sensitive text off the command line.

## Replace the desk with your own world

1. Copy `lesson.json`. A world is one actor's permitted, local observation. Supply your verb IDs, natural expressions, addresses and objects. Each object has a label and up to 16 aliases. Fill in observed distances and alignment. Increase generation when replacing objects. Each turn is independent. Exercise multi-step behavior separately.
2. `public_nouns` is an optional dictionary of words this character may know. Exclude secrets and undiscovered items. Remove it or use `--no-glossary` for the control. Mentioning an old, absent noun during a correction can cause a clarification. Count both prevented substitutions and missed requests.
3. Each case starts with world ID, language tag, utterance and an explicitly offered verb ID or an empty string. You may append the expected route, verb and target. Only `preview` specifies a verb and target. `clarify` asks another question, `cancel` withdraws a request and `none` returns the turn to your application or dialogue. The runtime receives only the first four fields and ignores the language tag for classification.
4. Run `python -I -B -S run.py --scene mine.json --report mine-result.json`. Review `missedStop`, `falsePreview`, `wrongTargetOrVerb` and `rightPreview`. Exact requires the route, verb and target on the first answer. P95 measures microseconds inside Ask, including the first call and any reread. Measure initialization, compilation, observation, rendering, sensors and external models separately. Short lists can put the cold call at P95.
5. Add `--check` for vocabulary, cancellation and stale-receipt tests. Labeled misses or a cross-host difference in route, verb, target or receipt eligibility cause exit 1. The report keeps reasons. Reserve new scenes for final acceptance and test occlusion, consent changes, corrections, reloads and competing actors. Keep development scores separate.

## Rehearsal and first response

`--prewarm` is opt-in. During scene load, a disposable actor processes eight synthetic lines and immediately retires any preview. No player input, shared session or confirmation is involved. In a loading screen call `ReaderWarmup.Run(sharedHead)` or `preload("res://addons/gamecue_reader/reader_warmup.gd").run(head)` once. Never repeat it every frame.

`setupUs` measures model and scene setup, `prewarmUs` is additional rehearsal time and `firstUs` measures the first real test input. All are in microseconds. Add the three to assess net waiting time. Process launch is excluded.

## Integration boundaries

- Copy `Godot/addons` into a fresh Godot 4.8 project. Follow `probes/reader.gd` to load `res://addons/gamecue_reader/speech.bin`. Include that non-resource file when exporting. Preview tokens belong to the current actor. Confirm only after user consent and a fresh observation.
- Copy `CSharp` into Assets in a fresh Unity project. Read the data with `Resources.Load<TextAsset>("GameCueLab").bytes` and use the types in `probes/reader.cs`. Try this in a separate project if you have the stable package. The kit includes the same assembly name.
- The in-memory probes exercise checks at confirmation and settlement. The host owns visibility, permission, generation, cancellation and physical position. Provide direct manual override. A preview conveys no authority to act. A simulation result cannot certify a physical device.

Two small int8 classifiers and a [role model](learning/model.json) share text features. They can disagree about requests, corrections, reports and withdrawals. They cannot grant permission or invent a target. Keep a manual stop independent of the language reader. A change of input always retires an outstanding request.

Created by LSM under Apache-2.0. AI assisted with test design and optimization, bilingual synthetic training examples, illustration and portions of the code. The examples and evaluation prompts are synthetic. Try an untouched set from your own game before enabling any action.
