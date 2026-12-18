# Which work survives a model swap?

[简体中文](ADAPT.zh-CN.md) · [Instructions for an AI assistant](skills/gamecue-models/SKILL.md)

The Windows x64 developer bundle includes digest-pinned CPU tools. Extract it to a short, writable local path, for example `D:\Cue`. Have Python 3.11 or later available. Command and motion checks also need the .NET 10 SDK. You supply the models. The portable source kit omits Tools and the optional StoryAdapter.exe.

1. Drop trusted **model data** into `Developer/Models`. File names do not matter. Keep installers, scripts, split files, archives and executable dependencies out of the inbox.
2. Double-click `Developer/adapt.cmd`. The first run checks file contents, hashes each input and follows the dependencies of the affected roles.
3. Find the printed overlay directory under `Developer/Builds`. Check `overlay.json` and try the result in a copy of your project. The tool leaves your installed game, saves and released builds alone.

**With no project examples, an encoder runs the station example.** To teach your own labels, copy `autofit/example.json` and its adjacent `autofit/example/` to `Project/`, rename the copied JSON to `recipe.json` and substitute your tasks and disjoint training and validation examples. Subsequent runs only need a model change. Moving a character, spawning a prop or revoking an action at runtime requires no training.

Keep the optional blind `test` paths separate from every task's context, training, calibration and validation files. They can be absent. The builder checks declared paths across all tasks before reading those files. A validation file cannot double as a context or development file. When only validation examples change, compare the new error counts even if the classifier and overlay are reused. A wrong active suggestion is a wrong result that selected a non-fallback option.

## What changes

| Input | What the builder does |
| --- | --- |
| A renamed file | Verifies contents and reuses valid cached products. Identical copies count once. |
| A new supported single-file GGUF encoder | Checks the width limit of 2,048 before conversion, then encodes the recipe, fits small task heads and calibrates each model independently. Equal vector width does not make two models interchangeable. |
| Floating-point GGUF | Converts to Q8_0 by default with the pinned llama.cpp quantizer. Keeps the original. Already quantized inputs pass through. Inspect conversion metadata for mixed precision. |
| Edited training data | Computes missing text vectors and fits the affected tasks. A guard-only change needs recalibration. Validation edits do not train the heads. |
| Compatible Qwen2 story GGUF | Checks the layout and prompt format, then probes a local worker and cancellation. The original model uses its pinned worker. Other compatible files need the optional adapter. |
| GameCue GC09 reader | Replays development commands with the supplied weights, then prepares C# and Godot data. |
| GameCue GCG1 motion profile | Checks the fixed-point format, checksum and pose bounds. Generates C# and Godot constants. A story swap cannot change training samples for the gesture. |
| Unknown format, conflict, worker or integrity failure | Reports the issue and leaves the active pointer in place. Unsupported architectures require a trusted adapter. There is no network fallback. |

The pipeline does not train a foundation model or execute inbox scripts. GGUF version, layout and tensor formats have limits. Only load weights you trust. Container checks cannot guarantee the behavior of a native loader on arbitrary bytes. Review the terms for your models, data and third-party libraries separately before distributing them.

## Load a candidate

- `Builds/active.json` points to the last complete candidate. See `ready.root` for the copy source. A role missing from the inbox can keep its previous candidate if it passes the current compatibility checks. Submitted encoders replace the encoder set together. When you supply several, choose a separate overlay under `Candidates` for each. The tool does not choose or vote for a winner. Only one distinct input per other role is allowed. Start in a fresh `--state` directory for an empty configuration.
- Merge `CSharp` and `Godot` changes into a **copy** of the full SDK. The Godot encoder overlay includes `addons/gamecue_ai`, the native libraries and `gamecue` data. In Godot 4.8, register `res://addons/gamecue_ai/client.gd` as the `GameCueAI` autoload. Include the model and JSON on export. Follow the [encoder guide](autofit/ENCODER.md). Encoders that require a prefix use a prefix-aware host. The `Python` path pairs with `Encoder/head.json` and cannot silently omit its prefix for plain Godot export.
- For `GameCueStory`, keep `storyManifestSha256` in trusted configuration outside the worker directory. Follow the [worker guide](autostory/README.md). Validate answers and interruption after every change. Passing a startup probe only establishes compatibility.
- Keep enough space for the source, conversions, caches and standalone overlay copies. Never edit the cache, pointer or receipts. Keep local reports and game assets out of public submissions.

## Command line

Run from `Developer`. `--plan` writes no cache and runs no models. A pending conversion or `evaluate_dependencies` leaves the encoder's recipe, tools and training needs to be checked at build time. `--cache-only` populates caches without switching the active pointer. `--verify` checks stored files, compatibility with the current SDK and the `ready` reference to the copyable overlay. Supply a fresh report path for `--out`.

### Swapping a gesture without refitting an encoder

When only a gesture, story or reader arrives, a compatible installed encoder can stay in use. The report marks this as `retainedRecipeNotChecked: true`. The project recipe, training, calibration and validation examples were not read. Changing those files produces no new scores in this run. The same applies to `--verify` and `--refresh`.

To apply a recipe or example change, submit **all encoders to keep** in `Models` and build normally. Try [walking to the gate or waiting](autofit/ENCODER.md) in a separate state directory with a trusted embedding model and the matching tools. Merge the result into a copy of the SDK.

```powershell
python -X utf8 -I -B -S adapt.py --recipe autofit/gate/recipe.json --state GateBuild --plan --lang en
python -X utf8 -I -B -S adapt.py --recipe autofit/gate/recipe.json --state GateBuild --lang en
python -X utf8 -I -B -S adapt.py --state GateBuild --verify --lang en
```

`recipe_requires_encoder` means the selected recipe cannot apply to this operation. Submit encoders in a normal build or plan. Omit `--recipe` when swapping only other roles, verifying or refreshing. For `missing_recipe`, check the JSON path. Both errors preserve the active pointer.

### After an SDK update

Run `--verify` against the same `--state` directory. For a separate SDK, pass `--kit` with the trusted DevKit directory. Check `error` and `recovery` in the JSON report. A failed check leaves the active pointer and previous overlay in place.

| Result | Next step |
| --- | --- |
| `stale_reader_check` or `stale_motion_check` | Run `python -I -X utf8 -B -S adapt.py --refresh --lang en`, then `--verify`. The tool reuses the checked GC09 or GCG1 bytes and reruns only outdated probes with the .NET 10 SDK. |
| `reader_kit_unavailable` or `motion_kit_unavailable` | Restore the intact SDK and its matching checksum file. Check the path given to `--kit`. |
| `stale_encoder_runtime` | Use `--refresh` with the current full tool bundle to update the Godot overlay. No classifier training is needed. |
| `stale_encoder_protocol` | The current tools cannot use an old head. Resubmit **all encoders you want to keep** with their original recipe, profiles, precision and threads, then verify. Compatible cached vectors and classifiers can be reused. |
| `stale_story_runtime` | The cached worker failed the current offline checks. Resubmit the story model with the current full bundle and verify again. |

`--refresh` uses the active set without scanning `Models` or fitting new heads. It can update the active pointer. A normal partial swap also checks retained roles. When a cached reader or gesture needs a new check, its decision includes `retainedInput: true`. Keep the previous overlay with its matching tools for rollback.

### Commands and profiles

```powershell
python -I -X utf8 -B -S adapt.py --plan --lang en
python -I -X utf8 -B -S adapt.py --json --out report-01.json
python -I -X utf8 -B -S adapt.py --verify --lang en
python -I -X utf8 -B -S adapt.py --precision keep --state TestFloat --lang en
```

Store encoder options in `Project/profiles.json`, keyed by the original model's lowercase SHA-256. The project can keep profiles for several models. Only exact matches in this run apply. A motion, reader or story swap alone skips this file. For each encoder, check `profile` in the report. It shows `project`, `explicit` or `default`. A new model with no matching entry uses the defaults, including an empty prefix. Check the model author's prefix requirements before using it. `unusedProfiles` counts unmatched project entries when the file is read. To require a specific set of entries, pass `--profiles path.json` instead. Every key in this explicit file must correspond to an encoder in the inbox, or the run stops with `unknown_profile`.

Request Q4_K_M for floating models with `--precision q4`. `--threads` takes 1 to 8, default 2. Check `error` and the reported stage for invalid inputs, missing tools or storage failures. Record first use, warm P95, repairs, withdrawals, wrong previews and actual game writes on your target hardware.
