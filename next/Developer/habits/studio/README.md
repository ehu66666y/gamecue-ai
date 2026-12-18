# Let a character suggest a gesture and the story decline it

[简体中文](README.zh-CN.md) · [Study protocol](PROTOCOL.md) · [Development results](development.json)

The optional [studio.gch](studio.gch) profile can offer a small nod, a raised finger or nothing. The story model sees the scene, plot, beat, tone, traits and history. It can decline the offered gesture. The game still owns permission, cancellation, clips and visible receipts. The profile has no gameplay authority.

## Try it offline

Use Python 3.10+ from this directory. Only the standard library is required. Choose unused output names.

```text
python -X utf8 -I -B -S train.py fit --out rebuilt.gch
python -X utf8 -I -B -S ../teach.py predict rebuilt.gch ferry.json ferry-results.json
python -X utf8 -I -B -S train.py verify
```

The four [ferry cues](ferry.json) adapt training examples. Thanking the ferryman suggests `small_nod` at 439. With two confirmed nods, the same line produces an empty map. Explaining the mooring rule now offers `index_raise` at 541. Listening for the bell stays quiet. These integers rank proposals. They are not probabilities. This example needs no story worker.

## Teach a different character

The frozen recipe uses 240 rows from [dialogue.tsv](dialogue.tsv) and 180 from [situations.tsv](situations.tsv). Each line has a beat, tone and preferred intent separated by tabs. The 420 AI-authored combinations include 418 distinct beat strings and 150 tones. Two beats occur with different tones. Each intent occurs 140 times. The trainer adds a regular English third-person spelling of the initial verb to the extra words. It leaves the original descriptors intact. The resulting 34,481-byte profile contains 1,548 features. A lead below 100 points suppresses a proposal. Two consecutive identical receipts block another repetition.

For your own catalog, copy the [cue](../examples/cues.json) and [preference](../examples/preferences.json) formats to separate files. Include the actor's role, recurring markers, quiet beats and histories that differ by context. Pair each cue ID with exactly one intended gesture or `still`. Keep entire scenes aside for evaluation. Supply up to eight gesture IDs in the same catalog on every row. See [training fields and limits](../README.md).

```text
python -X utf8 -I -B -S ../teach.py fit ../examples/cues.json ../examples/preferences.json cast.gch --repeat 2 --margin 100
python -X utf8 -I -B -S ../teach.py predict cast.gch ../examples/cues.json cast-results.json
```

## Connect a game

Copy the matching [habits](../runtime) and [direction](../../direction/runtime) scripts beside the kit runtime. Load the profile once as ASCII text with the catalog `index_raise`, `small_nod`. In Unity, import a copy with the extension `.txt`. In Godot, include the data file in the export. Check `Ready` or `is_ready()` before play. Give the scorer and director the same actor traits. Use empty arrays for missing traits and receipts.

```csharp
// Construct once. Reuse habits for later lines.
var habits = new GestureHabits(profileText, catalog);
var scores = habits.Scores(frame.Plot, frame.Beat, frame.Tone, traits, played);
var ticket = direction.Begin(worker, nowMs, frame, scores);
```

```gdscript
var habits = preload("res://addons/gamecue_reader/gesture_habits.gd").new(profile_text, catalog)
var scores = habits.scores(frame.plot, frame.beat, frame.tone, traits, played)
var ticket = direction.begin(worker, now_ms, frame, scores)
```

Pass an empty map through unchanged so it can skip the worker. Passing `null` delegates the full eligible catalog. On a null ticket skip the line. Otherwise tick the ticket each frame, clear the previous additive pose when needed, and acknowledge it only after the pose was visible. Follow the [ticket and cancellation guide](../../direction/README.md).

**Across saves**, keep the profile fixed and store receipts per world, save and actor. Persist the director's `ExportMemory()` and `ExportTrends()` together, plus your scorer's `played` array in oldest-first order. Restore with `ImportMemory(memory, trends, nowMs)` and the same catalog and moment order. Godot uses snake_case. Keep up to 64 scorer receipts. Only the last four affect the repeat penalty. Record a gesture after successful `ConfirmVisible`, or `none` for witnessed stillness. Do not append a proposal, a veto alone or a timeout. The game must retain this data. The profile never retrains itself.

## What the figures mean

| Old public development rows | Correct | Unwanted | Missed | Other gesture |
|---|---:|---:|---:|---:|
| Legacy, hold out each scene | 27/60 | 1 | 32 | 0 |
| Raw 420 | 33/60 | 4 | 22 | 1 |
| Studio 420 with inflections | 42/60 | 1 | 17 | 0 |

The old rows informed feature choices. Studio matched 20 of 21 still beats and 22 of 39 requested movements before story review. The sheets contain no personal history and the English word heuristics do not interpret free-form dialogue. These synthetic preferences cannot establish human acting quality or long-term learning.

## What happened on the next 60 lines?

Five newly written scenes had 37 intended movements and 23 still moments. The profile and scoring code were locked before another AI session wrote the [cues](open/cues.json) and [preferences](sealed/preferences.json). The author and player were simulated. [Predictions](predictions.json) were saved before opening the key. Read the [procedure](PROTOCOL.md) and [scorecard](scores.json).

| Policy | Match / 60 | Unwanted | Missed | Wrong gesture | P95 of the measured step |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original profile | 28 | 1 | 28 | 3 | 21.1 µs |
| Studio | 38 | 4 | 18 | 0 | 26.8 µs |
| Story worker with all choices | 21 | 6 | 25 | 8 | 672.043 ms |
| Studio, then story veto | 29 | 0 | 31 | 0 | 335.575 ms |

Start with Studio as a suggestion for the animator. With a veto the actor stayed still on all 23 quiet lines and missed 31 of the 37 desired movements. This test gives no reason to enable a second opinion by default. Keep it asynchronous. Drop late replies and continue the line without a gesture.

The two local times measure Python scoring on loaded profiles. The worker times cover actual calls to Qwen2.5-0.5B Q4_K_M on the CPU. Across both catalog orders the worker received 120 full-choice requests and 46 veto requests. Studio skipped 74 calls. Reversing the order did not change any selection. The three engine probes checked the same local scores and worker inputs. These repetitions add no new acting examples.

From this folder run `python -X utf8 -I -B -S blind.py verify` to reconstruct the recorded trial offline. Use `python -X utf8 -I -B -S test.py --scratch scratch` for the earlier development rehearsal with simulated failures. The captured worker and original SDK are pinned. Replaying the evidence needs neither weights nor an API key.
