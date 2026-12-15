# Which work survives a model swap?

[简体中文](ADAPT.zh-CN.md) · [Instructions for an AI assistant](skills/gamecue-models/SKILL.md)

The Windows x64 developer bundle includes digest-pinned CPU tools. Extract it to a short, writable local path, for example `D:\Cue`. Have Python 3.11 or later available. Command and motion checks also need the .NET 10 SDK. You supply the models. The portable source kit omits Tools and the optional StoryAdapter.exe.

1. Drop trusted **model data** into `Developer/Models`. File names do not matter. Keep installers, scripts, split files, archives and executable dependencies out of the inbox.
2. Double-click `Developer/adapt.cmd`. The first run checks file contents, hashes each input and follows the dependencies of the affected roles.
3. Find the printed overlay directory under `Developer/Builds`. Check `overlay.json` and try the result in a copy of your project. The tool leaves your installed game, saves and released builds alone.

**With no project examples, an encoder runs the station example.** To teach your own labels, copy `autofit/example.json` and its adjacent `autofit/example/` to `Project/`, rename the copied JSON to `recipe.json` and substitute your tasks and disjoint training and validation examples. Subsequent runs only need a model change. Moving a character, spawning a prop or revoking an action at runtime requires no training.

## What changes

| Input | What the builder does |
| --- | --- |
| A renamed file | Verifies contents and reuses valid cached products. Identical copies count once. |
| A new supported single-file GGUF encoder | Encodes the recipe, fits small task heads and calibrates them independently for each model. Equal vector width does not make two models interchangeable. |
| Floating-point GGUF | Converts to Q8_0 by default with the pinned llama.cpp quantizer. Keeps the original. Already quantized inputs pass through. Inspect conversion metadata for mixed precision. |
| Edited training data | Computes missing text vectors and fits the affected tasks. A guard-only change needs recalibration. Validation edits do not train the heads. |
| Compatible Qwen2 story GGUF | Checks the layout and prompt format, then probes a local worker and cancellation. The original model uses its pinned worker. Other compatible files need the optional adapter. |
| GameCue GC09 reader | Replays development commands with the supplied weights, then prepares C# and Godot data. |
| GameCue GCG1 motion profile | Checks the fixed-point format, checksum and pose bounds. Generates C# and Godot constants. A story swap cannot change training samples for the gesture. |
| Unknown format, conflict, worker or integrity failure | Reports the issue and leaves the active pointer in place. Unsupported architectures require a trusted adapter. There is no network fallback. |

The pipeline does not train a foundation model or execute inbox scripts. GGUF version, layout and tensor formats have limits. Only load weights you trust. Container checks cannot guarantee the behavior of a native loader on arbitrary bytes. Review the terms for your models, data and third-party libraries separately before distributing them.

## Load a candidate

- `Builds/active.json` points to the last complete candidate. See `ready.root` for the copy source. A role missing from the inbox retains its previous candidate. Submitted encoders replace the encoder set together. When you supply several, choose a separate overlay under `Candidates` for each. The tool does not choose or vote for a winner. Only one distinct input per other role is allowed. Start in a fresh `--state` directory for an empty configuration.
- Merge `CSharp` and `Godot` changes into a **copy** of the full SDK. The Godot encoder overlay includes `addons/gamecue_ai`, the native libraries and `gamecue` data. In Godot 4.8, register `res://addons/gamecue_ai/client.gd` as the `GameCueAI` autoload. Include the model and JSON on export. Follow the [encoder guide](autofit/ENCODER.md). Encoders that require a prefix use a prefix-aware host. The `Python` path pairs with `Encoder/head.json` and cannot silently omit its prefix for plain Godot export.
- For `GameCueStory`, keep `storyManifestSha256` in trusted configuration outside the worker directory. Follow the [worker guide](autostory/README.md). Validate answers and interruption after every change. Passing a startup probe only establishes compatibility.
- Keep enough space for the source, conversions, caches and standalone overlay copies. Never edit the cache, pointer or receipts. Keep local reports and game assets out of public submissions.

## Command line

Run from `Developer`. `--plan` writes no cache and runs no models. Dependencies downstream of a conversion can only be estimated. `--cache-only` populates caches without switching the active pointer. `--verify` checks stored products. Supply a fresh report path for `--out`.

```powershell
python -I -X utf8 -B -S adapt.py --plan --lang en
python -I -X utf8 -B -S adapt.py --json --out report-01.json
python -I -X utf8 -B -S adapt.py --verify --lang en
python -I -X utf8 -B -S adapt.py --precision keep --state TestFloat --lang en
```

Request Q4_K_M for floating models with `--precision q4`. `--threads` takes 1 to 8, default 2. Use `Project/profiles.json` or `--profiles` to pass encoder options keyed by the original SHA-256. Check `error` and the reported stage for invalid inputs, missing tools or storage failures. Record first use, warm P95, repairs, withdrawals, wrong previews and actual game writes on your target hardware.
