# Fit an offline encoder to a game

[简体中文](ENCODER.zh-CN.md) · [Two-language starter recipe](example.json)

The encoder stays frozen. GameCue learns small classifiers for your game's allowed IDs. A player asking about a broken wheel can get the mechanic's authored line. For controls, the classifier returns a suggestion and the game keeps authority over confirmation and movement.

## Try the station example

Use Python 3.11 or newer with its standard library on Windows x64. The full developer bundle includes Godot 4.8 stable in `../Tools/engine` and the matching GameCue CPU runtime in `../Tools/native`. For the portable source kit, supply these tools separately. In either case, provide your own trusted local GGUFs and recipes. Keep tools in a different directory from the models.

Run in the folder containing `encoder.py`. Set `GAMECUE_ENCODER` to one embedding GGUF, `GODOT_CONSOLE` to the executable and `GAMECUE_NATIVE` to the directory containing `gamecue.gdextension`. The example uses two CPU threads.

```powershell
$tools = @('--engine', $env:GODOT_CONSOLE, '--runtime', $env:GAMECUE_NATIVE)
$state = Join-Path $env:LOCALAPPDATA 'GameCueAI/Station'
$fit = @('fit', '--source', $env:GAMECUE_ENCODER, '--state', $state, '--recipe', 'example.json')
$report = python -I -B encoder.py @fit @tools | ConvertFrom-Json
$model = $report.models[0]
if (-not $model.seal) { throw $model.error }
$model | Select-Object status, dimension, pooling, encoded, vectorHits, trained
$saved = @('--artifact', (Join-Path $state $model.artifact), '--seal', $model.seal)
python -I -B encoder.py predict @saved @tools --source $env:GAMECUE_ENCODER --task station.ask --language en --text 'Can you fix my bike?'
python -I -B encoder.py @fit
```

The last call omits the tools. An unchanged example should return `reused`, 48 vector hits, zero encodes and the same seal. A missing vector needs the two tool paths again. A fresh query always uses the pinned source and tools unless a guard has already forced the fallback. No query history is saved.

Repeat `--source` for more models. The name, language and dimension never substitute for a full SHA-256. A renamed GGUF can reuse its entire result. Two different files with the same width get separate classifiers. Floating and already quantized inputs run as supplied. An unsupported model or a missing prerequisite gets its own `failed` or `blocked` entry. Check every entry. The CLI exits with code 1 if any entry fails or is blocked.

## What changes on a second run

| Change | Work performed |
| --- | --- |
| Same bytes, even at a different path | Verify the records and replay the audit from cached vectors |
| New source bytes, input prefix, adapter or thread count | Encode in a separate feature space and fit the tasks for that space |
| New training text or label for one task | Encode only absent text, then rebuild that task's classifier or classifiers and its language policies |
| Calibration examples, block phrases or halt phrases | Refit affected thresholds using existing heads and any matching vectors |
| Different scene bindings or Godot reservation | Reissue the profile with the updated bindings or time allowance |
| Validation changes alone | Replay after sealing, with no classifier or threshold updates |

`trained` and `calibrated` list the tasks that needed those operations. A task can appear in both lists. `reused` lists untouched classifiers and policies. Counts refer to distinct input strings. The private SQLite file stores normalized vectors, heads, policies and integrity checks. Exports in `artifacts/` use the SHA-256 of their exact bytes as the filename. Retain the seal independently. A damaged entry stops that model's run. Use a new state directory for a clean rebuild and keep the previous one for inspection.

Keep this cache private. Vectors can carry information about training inputs. The exported profile includes authored scene options, fallback lines, guards and learned weights. Review it before sharing. The integrity checks detect damage and accidental substitution. They do not authenticate a cache supplied by a stranger.

## Put your own scene in the recipe

Start from [example.json](example.json) and its [Chinese](example/desk.json) and [English](example/desk.en.json) cues. Fit v1 supports 1–32 tasks, each with 2–8 authored options, matching order across languages and a fallback. A dialogue fallback has a separate ID. A control fallback must be an idle or stop option. Keep every reference a local relative JSON path. Give each row a stable ID, language, input and expected ID as in [train.json](example/train.json).

* By default, provide at least two development examples per language and label. Each group reserves a quarter rounded half up, with a minimum of one, in salted ID order. An explicit task-level `calibration` file keeps the full `train` split for fitting. Both must then cover every label in every language. Limit the resulting fitting split to 512 rows per task.
* Author a separate `validation` file covering those labels. IDs and normalized phrases must be unique across splits in a task. Validation text must also stay out of the other tasks' development rows. The final classifier and policy bytes are sealed before validation is read. Changing validation labels cannot change that seal. The builder never opens `test` files and they can be absent. Before opening any task data, it rejects the use of a test path for another purpose or a validation path for context, training or calibration.
* Training uses class-balanced ridge regression on L2-normalized embeddings. For three or more labels, the three int8 heads predict the full label, active versus fallback and the active target. Each language calibrates margin and review policy. Every wrong active suggestion costs five, a missed active suggestion costs one. A second head cannot promote a rejected control. Compare alternatives using `calibration` only. `validation` reports held-out errors and wrong active suggestions by task and language.

For a model requiring an instruction prefix, pass `--profiles` with a JSON object keyed by the full lowercase model digest. A value such as `{"prefix":"classification: ","pooling":"mean","dimension":768,"reserveUs":6000}` prepends that exact text. Use the publisher's instructions for your model. The default prefix is empty. Pooling and dimension are optional checks on what the adapter actually returns. The supported values are mean (1), CLS (2) and last token (3), with widths 1–2048. The fixed default Godot reservation is 4,000 microseconds. Set it to a suitable allowance after measuring your own host. It is a budget setting, separate from a latency measurement.

## Choose between walking and waiting

The [gate recipe](gate/recipe.json) has two options. A courier can propose walking to the gate or stay put. The fallback `rest` comes last in the authored options. Control tasks allow 2–8 options including a designated `idle` or `stop` fallback. Dialogue tasks have 2–8 routes plus a separate fallback.

With one alternative to the fallback, Fit trains one direct int8 classifier. Each language calibrates its own margin. A weak vote, halt phrase or block phrase selects the fallback. Check `validation.wrongActive` on separate examples after fitting and calibration. This example demonstrates the wiring and cannot estimate accuracy on real players. Existing multi-option tasks retain their three heads and can reuse compatible training results.

From this directory replace `example.json` with `gate/recipe.json` in the fit command above. For prediction use `--task yard.gate --language en --text 'Walk over to the gate.'`. In Godot copy the [English request](gate/gate.en.json), add `input`, set the current `revision` and call `await GameCueAI.specialize(request, "auto", 32)`. Keep player confirmation, live target and permission checks and a separate stop control. A binary task has no second review head. Explicit `review` returns the fallback with `reviewUnavailable`.

A Godot export containing any binary control also includes [specialists.gd](addons/gamecue_ai/specialists.gd). Install the matching addon first, merge the export and keep the new script. Godot candidates from `adapt.py` include it. For a prefix-aware custom callback, copy this script to the matching addon directory as well. Multi-option-only exports keep their original layout.

From the developer kit root run `python -X utf8 -I -B -S checks/check_adapt12.py` for synthetic-vector tests. Add `--engine "$env:GODOT_CONSOLE" --addon Tools/addon` to exercise a local Godot 4.8 callback. Point the variable at the Windows x64 console executable with the main executable beside it. A source checkout can use its `godot/addons/gamecue_ai` directory in place of `Tools/addon`. These checks do not load real weights.

## Use the result in Godot

For an empty prefix, export to a new directory.

```powershell
python -I -B encoder.py export-godot @saved --out StationExport
```

The station export contains `gamecue/profile.json` and `gamecue/bundle.json`. Supply the exact selected file as `gamecue/intent.gguf` in your own project alongside the matching GameCue addon and native runtime. The manifest checks size and SHA-256. Include the JSON and GGUF resources in the Godot export. Submit your matching authored request with `await GameCueAI.specialize(request, "auto", 32)` and handle fallback, expiry, cancellation and confirmation in the game.

A prefixed encoder needs a host that prepends the same string. Use `predict` or provide that encoder to `GameCueAI.configure_specialists` with the artifact's nested `profile` and its model digests. The generic Godot exporter refuses to drop a required prefix. All executable components are verified against the hashes in [encoder_host.py](encoder_host.py) before launch in an isolated temporary project. The runner never installs tools, downloads weights or searches for executables beside a model.

Verify the [five-encoder gate capture](../checks/GATE.md) offline or repeat it locally.
