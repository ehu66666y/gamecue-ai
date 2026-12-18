# Teach a character when to gesture

[简体中文](README.zh-CN.md)

This optional scorer learns from your direction notes. It proposes one cosmetic gesture or stays silent. `GestureDirection` still checks availability and cooldowns, and its story provider can veto the proposal. The scorer cannot play a pose, submit work, touch saves or perform gameplay actions.

## Teach your own catalog

Run from this folder with Python 3.10+ and the standard library. Use new output filenames.

```text
python teach.py fit examples/cues.json examples/preferences.json cast.gch --repeat 2 --margin 100
python teach.py predict cast.gch examples/cues.json predictions.json
```

The [six cues](examples/cues.json) give an usher and a pilot the same polite welcome. Their [preferred performances](examples/preferences.json) differ. Reuse descriptor words across scenes. Include quiet lines and varied histories. Keep separate scenes for evaluation.

* Pair each unique `id` with an `intent` equal to a catalog ID or `still`. Optional `reason` is explanatory text. ID, scene and reason never enter the feature table.
* Supply `plot`, `beat`, `tone` and the same 1–8 unique `choices` on every cue, in any order. Optional fields are `scene`, `role`, `traits`, `words` and `played`. Traits and extra words each allow up to eight distinct markers.
* Markers use 1–32 ASCII letters, digits, dots, underscores or hyphens. Gesture IDs are case sensitive. Reserve `still` and `none`. Supply up to 64 receipts for the current actor, oldest first. Append only confirmed visible gestures or `none` for witnessed stillness. Discard guesses and timeouts.

## Use in a game

Copy the appropriate [runtime](runtime) script. Load the profile once as text. In Unity import a copy as `.txt` for `TextAsset.text`. In Godot include the data file in export. The score call uses the same catalog as your direction helper.

```csharp
// LSM.GameAI, C# 8. Construct once, then score each new line.
var habits = new GestureHabits(profileText, catalog);
var scores = habits.Scores(frame.Plot, frame.Beat, frame.Tone, traits, played, role, words);
var ticket = direction.Begin(worker, nowMs, frame, scores);
```

```gdscript
var habits = preload("res://gesture_habits.gd").new(profile_text, catalog)
var scores = habits.scores(frame.plot, frame.beat, frame.tone, traits, played, role, words)
var ticket = direction.begin(worker, now_ms, frame, scores)
```

Use empty arrays for absent traits and receipts. The last two arguments are optional. Check `Ready` or `is_ready()` at load. Invalid profiles or inputs, unfamiliar beats without any matching tone or extra word, ties and low margins yield **an empty map**. Pass it through to skip the line. Pass `null` only when intentionally delegating the full eligible catalog. Continue using the normal direction ticket and visible-receipt callbacks.

## What it learns

GCH1 stores sorted word votes, four-character prefixes of longer words and learned last-gesture and streak evidence. It splits markers at punctuation and folds ASCII case. Each vote measures excess over uniform class support with one uniform pseudo-observation. Beat, tone and extra words have twice the weight of background descriptors. Scores are integers up to 1000 used only for ranking.

The last four receipts subtract 100, 50, 25 and 12 points from matching gestures, newest first. `--repeat 1..4` caps consecutive repeats. Zero disables these deductions and the cap while retaining learned history and game rules. The winner must beat the runner-up including stillness by `--margin 1..1000`. The trainer accepts up to 10,000 pairs. Profiles allow 2,048 features and 131,072 ASCII bytes. SHA-256 detects damage. Distribute trusted data and avoid sensitive descriptors.

## Development evidence

[example.gch](example.gch) is an 8,572-byte profile fitted on **all 60 public development cues**, separate from the six-row tutorial. For [evaluation](results.json), each of five scenes was held out in turn, with 48 training rows and 12 predictions. Each raw row lists ID, preference, proposal and score. The scorer matched **27/60** including 20/21 still beats and 7/39 requested gestures. It missed 32 movements, proposed one unwanted movement and chose the other gesture zero times. Reversing the catalog changed no result. Sparse shared vocabulary limits transfer. These are synthetic local proposals before any story-model veto.

The .NET 10, Unity 2022.3.62f2c1 Mono and Godot 4.8 probes agreed on 231 rows each, including malformed profiles and history rollover. A supplied test provider exercised skip, veto and acceptance. No renderer or real AI ran. To repeat the 51 portable checks, run `python check.py --kit ../DevKit --engine "$godot" --editor "$unity" --out local.json` with the Godot console and Unity Editor paths. Add `--direction ../direction` for integration and `--study ../direction/transfer` when the source checkout includes the public collection.
