# Rehearse a model swap

[简体中文](BINDING.zh-CN.md) · [Performances](../README.md) · [Prepare a model](../../SWAP.md)

Run these commands from a trusted, assembled `Developer` kit with Python 3.11+. A normal sample build keeps the bundled motion model and the stock story worker pin. To try your own models, bind either role or both when creating a **fresh** sample. No build command on this page runs a model or changes an installed game.

## The Third Chime with your model

If you already have a verified `GameCueStory` directory in `$story` and the manifest SHA-256 from your trusted build record in `$pin`, set `$godot` to the Godot 4.8 console executable. On Windows x64, run

```powershell
$project = Join-Path $env:TEMP ("Chime-" + [guid]::NewGuid())
python -ISB -X utf8 performance/sample/build.py --engine godot --out $project --story $story --manifest-sha256 $pin
if ($LASTEXITCODE) { throw 'Sample build failed' }
& $godot --path $project -- "--story=$story"
```

Use an absolute local path for `$story`. Without the final `--story` argument the game stays in local mode. With it, wait for the reviewer to be ready. Press **1**, then **Esc** midway through the line. Press **H** and try **1** again. The line should continue without an occupied hand lifting. A missing or rejected reviewer leaves dialogue running and skips the pose.

## Choose how to review a gesture

These options work for **both engines**. Pass them to `build.py` alongside `--story` and `--manifest-sha256`. They never turn on a worker by themselves.

| Build options | Godot / C# worker call | What the reviewer sees |
|---|---|---|
| No extra flags | `start` / `Start` | The original ticket |
| `--accent` | `start_accent` / `StartAccent` | A short description asking whether the proposed gesture fits this moment |
| `--delivery FILE --delivery-sha256 HASH` | `start_directed` / `StartDirected` | The same description with an optional hint for this tone |

For [Accent](../accent/README.md) alone, append `--accent` to the first build command and choose a fresh output path. A delivery table implies Accent. Passing both also works. The game retains control of the candidate, interruption and visible pose confirmation. In local mode the table has no effect.

To try both engines with the same five tones, reuse `$story` and `$pin` from above. This example creates a small table with a known digest. The first Chime line uses `emphatic` and the Ferry example uses `clear`.

```powershell
$table = Join-Path $env:TEMP ("Chime-" + [guid]::NewGuid() + ".gcvm")
$bytes = [Text.Encoding]::ASCII.GetBytes("GCVM1`nclear`t-`nemphatic`t+`nfirm`t-`nintent`t-`nrelieved`t?`n")
$file = [IO.File]::Open($table, [IO.FileMode]::CreateNew)
try { $file.Write($bytes, 0, $bytes.Length) } finally { $file.Dispose() }
$tablePin = 'af0c5284d53abe2854acaf904e916e0a4f14e3681cdff42010ac13a8c0978331'
$review = @('--story', $story, '--manifest-sha256', $pin,
            '--delivery', $table, '--delivery-sha256', $tablePin)
$project = Join-Path $env:TEMP ("Chime-" + [guid]::NewGuid())
$ferry = Join-Path $env:TEMP ("Ferry-" + [guid]::NewGuid())
python -ISB -X utf8 performance/sample/build.py --engine godot --out $project @review
if ($LASTEXITCODE) { throw 'Chime build failed' }
python -ISB -X utf8 performance/sample/build.py --engine unity --out $ferry @review
if ($LASTEXITCODE) { throw 'Ferry build failed' }
foreach ($sample in $project, $ferry) {
    $receipt = Get-Content -Raw -LiteralPath (Join-Path $sample 'binding.json') | ConvertFrom-Json
    if ($receipt.review -ne 'directed' -or $receipt.delivery.sha256 -ne $tablePin -or
        $receipt.story.manifestSha256 -ne $pin) { throw 'Unexpected binding' }
}
```

Launch Chime with `& $godot --path $project -- "--story=$story"` or use the generated Ferry helper below. The receipt records `review` as `accent` or `directed` for these modes. A directed receipt also records the table format, digest and row count.

For your own table, use the GCVM1 output and separately trusted digest from [build_table.py](../delivery/build_table.py). Use the exact ASCII bytes, starting with `GCVM1` and LF, then 1–4096 rows of `marker<TAB>hint<LF>`. Markers contain 1–32 characters from `[A-Za-z0-9_.-]`, in strictly increasing ASCII order. `+` suggests lively emphasis, `-` suggests a softer delivery, and `?` or a missing tone adds no hint. Matching is case-sensitive. A BOM, CRLF, duplicate key, invalid pin or missing final LF fails before project creation.

## From a verified swap to both roles

For an existing `Builds` directory under your control, this also works when one role was retained. Keep the state unchanged while staging. Use the state from the approved build and keep the approved pins separately when moving the sample.

```powershell
$state = 'Builds'
$check = python -ISB -X utf8 swap.py --verify --state $state --json | ConvertFrom-Json
if ($LASTEXITCODE -or $check.status -ne 'verified') { throw 'Verify the selected build first' }
$active = Get-Content -Raw -LiteralPath (Join-Path $state 'active.json') | ConvertFrom-Json
if ($active.digest -ne $check.digest -or !$active.roles.story -or !$active.roles.motion) { throw 'Expected the verified story and motion pair' }
$ready = (Resolve-Path -LiteralPath (Join-Path $state $check.ready)).Path
$story = Join-Path $ready 'GameCueStory'
$motion = Join-Path $ready 'Godot/addons/gamecue_reader/gesture_weights.gd'
$pair = @('--story', $story, '--manifest-sha256', $active.roles.story.manifest,
          '--motion', $motion, '--motion-sha256', $active.roles.motion.source)
$project = Join-Path $env:TEMP ("Chime-" + [guid]::NewGuid())
python -ISB -X utf8 performance/sample/build.py --engine godot --out $project @pair
if ($LASTEXITCODE) { throw 'Sample build failed' }
& $godot --path $project -- "--story=$story"
```

For motion alone, supply only `--motion` and `--motion-sha256`. The file can be the original 141-byte GCG1 or the exact Godot constant generated by `swap.py`. The pin always identifies the 141 bytes. The builder extracts and checks the model, then generates fresh source for the chosen engine. It never executes overlay scripts. The generated sample contains the selected motion weights, so check permissions before sharing it.

## Unity Ferry

Use the same `$pair` to stage Unity. Follow the [Ferry setup](../README.md) and leave **Local Only** off for review.

```powershell
$ferry = Join-Path $env:TEMP ("Ferry-" + [guid]::NewGuid())
python -ISB -X utf8 performance/sample/build.py --engine unity --out $ferry @pair
```

For any bound story mode, call the generated helper once from your host with the absolute directory. If `starting` is false, check the directory, manifest and pins. Otherwise keep the worker alive across lines. Check `worker.Ready` before passing it to `ferry.Begin`, inspect `worker.Error` on a loading failure and call `worker.Close()` when leaving the scene.

```csharp
var worker = new LSM.GameAI.StoryWorker();
bool starting = GameCueSamples.GameCueStoryBinding.Start(worker, storyDirectory);
```

## What the pins cover

The builder uses the kit's [offline verifier](../../autostory/README.md). It writes hashes to `binding.json` and embeds the launch checks in the generated source. It neither stores the original paths nor copies any story executable or GGUF. At launch, the sample checks the small manifest and, for an adapted model, the GCS1 record. The client checks the executable and the worker verifies its assets. Two models can use the same adapter executable. A mismatched record stops review before startup.

The directed sample embeds the verified markers and signs as an escaped string. The runtime rechecks its format and SHA-256 before starting the worker. Keep private names out of markers and review the generated source before sharing it. The table file, authoring descriptions and encoder are unnecessary at runtime. Editing `binding.json` cannot change the compiled checks.

Keep the runtime folder trusted and unchanged during launch. For a new model, verify and stage a new sample. Never accept a hash supplied solely by the folder you want to check. Successful binding says nothing about decision quality. Compare identical lines and interruptions before adopting a change.

Run `python -ISB -X utf8 performance/sample/check_binding.py` for isolated tests with synthetic data. Add `--engine $godot` for headless launches in local mode and `--dotnet (Get-Command dotnet).Source` to compile and check the generated C# helper with .NET 10. The tests never start a story worker.
