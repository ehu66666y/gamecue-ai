# Voice cues for a single gesture

[简体中文](README.zh-CN.md) · [Actor API](../README.md) · [Local worker](../accent/README.md) · [Change an encoder](../../SWAP.md)

Your actor has a habit of raising one finger. In a tense scene the director has allowed a single opportunity. Should the actor emphasize this line? Declare your game's tone IDs once. An offline compiler compares their short descriptions with contrasting examples and produces a small ASCII lookup table. A local story model can then weigh the hint alongside scene, plot, recent actions and habits. The motion layer and the game still own strength, timing, interruption and animation.

## Compile at authoring time

Start in the Developer folder. This PowerShell example uses the activated encoder panel from `swap.py`. Set the three paths to your local deployment state, supported Godot console and verified native encoder runtime. The table does not contain model weights.

```powershell
python -ISB -X utf8 performance/delivery/build_table.py --profile performance/delivery/example.json --state $state --engine $engine --runtime $runtime --cache private/voice --out game/delivery.tsv
```

- Use `--only SHA256` repeatedly to select members of an active panel. Alternatively, replace `--state` with one or more `--model FILE SHA256` pairs for compatible GGUF encoders. Accept only files and pins you trust. This command never downloads a model.
- Keep the printed `sha256` pin in your trusted build configuration. Include the exact table bytes in the game. A repeat to the same path must be identical. Choose a fresh output name for changed data. Publication requires a filesystem supporting hard links.
- Keep the private cache on the development machine. Model, runtime identity, preprocessing prefix, vector shape and thread count define compatibility. Identical inputs can be compiled again without `--engine` and `--runtime` once cached. A changed sentence needs just its own new vector in each affected space. Changing a threshold or ID alone needs no new vectors. Changing one encoder rebuilds only that member's vectors. The ordinary motion and dialogue heads are independent.
- `--threads` is per encoder, 1–16, default 4. Members are evaluated in sequence. Use short descriptions within the encoder's context window. Keep invalidation failures visible. Rebuild in a fresh private cache if the original is corrupt.

## Bind at launch

Use an already verified native Windows worker folder, its executable pin, the table decoded as ASCII with LF line ends intact and the separate trusted table pin.

```csharp
bool started = worker.StartDirected(directory, workerSha256, tableText, tableSha256);
```

```gdscript
var started := worker.start_directed(directory, worker_sha256, table_text, table_sha256)
```

A bad table rejects startup. Wait for the worker to become ready and retain the local fallback on failure. Nominate one allowed pose via `BeginCue` / `begin_cue`, or let `Begin` nominate as usual. One eligible pose gets the compact review. Multiple options keep the original review. External and custom providers receive no hint. Unknown tones and `?` preserve the ordinary compact prompt. A hint can never authorize gameplay or force a pose.

## What gets scored

Each `tones` key is an exact, case-sensitive ID of 1–32 ASCII letters, digits, periods, hyphens or underscores. Supply 1–4096 keys and descriptions of at most 160 characters. The vocabulary is yours. Write descriptions and anchor examples in languages your encoders understand. Defaults are English. An optional `anchors` object can replace both banks, `expressive` and `restrained`, with 1–128 distinct descriptions each, equal in number. Set `prefixes` by encoder SHA-256 when it requires preprocessing. An explicit override supersedes its active prefix for this table only.

For each encoder, rank normalized dot products in each bank. Average the expressive-minus-restrained margins for the best match, top eight (or fewer) and the whole bank. Average these scores across encoders. A magnitude at or below `minimumMilli` (0–2000, in thousandths) or fewer than `minimumVotes` members matching the sign emits `?`. Both default to zero. To require agreement set `minimumVotes` to the size of the panel. These are similarity scores, not probabilities. Evaluate on fresh scenes and compare extra and missed gestures separately. Include pairs where the same tone has different meanings at different points in the plot.

Run `python -ISB -X utf8 performance/delivery/check.py` for deterministic fixture checks. Run `performance/accent/check.py` to check the actual host parsers and pipe. Neither test measures artistic quality or runs a real model.
