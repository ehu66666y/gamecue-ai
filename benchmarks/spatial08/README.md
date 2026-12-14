# Blind scene-reference comparison

[中文说明](README.zh-CN.md) · [Runtime semantics](../../docs/SCENE-REFERENCE.md)

This local study asks how often the host's public aliases and a two-dimensional grid can resolve an existing clarification. The SDK remains at the SceneReference implementation of revision `7a79619`. Neither worker loads a model, sends a request, runs an action nor reads an answer key.

## Run a synthetic pilot

```powershell
python -B benchmarks/spatial08/pilot.py
```

The pilot creates six invented worlds and 192 bilingual turns in a temporary directory. It tests both workers, a restricted scope, malformed and overlong inputs, input drift, a mismatched key, a modified seal, an inconsistent re-hashed policy and a labels-only run. The archived comparator in this test is fabricated. Its counts validate only the measurement procedure.

Run from the checkout root with Python 3.10+, the .NET 10 SDK and Godot 4.8 installed. The runner uses the console under `.artifacts/godot-4.8` or accepts `--godot` followed by the executable path. Each capture builds a C# 8 library targeting .NET Standard 2.1 with package sources cleared. Temporary worker projects and plaintext scoped inputs are under `.artifacts/spatial08` and removed on normal exit.

## Pin the public layout first

An independent author should work from `worlds.json` alone, before reading any requests. Supply a JSON array of six objects in world order, each with exactly `id` and `items`. Each item uses the corresponding world item ID in the same order. An invented example of one item follows.

```json
{
  "id": "sample04",
  "x": 1,
  "y": 0,
  "zh": [["玻璃"], ["环", "圆环"]],
  "en": [["glass"], ["ring", "loop"]]
}
```

X increases right and Y increases down. Coordinates are integers from −32767 to 32767. Each language has 1–8 groups with 1–8 public aliases per feature. A missing or malformed feature or coordinate forces abstention on affected trials in the arms that need it. Invalid identity or order prevents a meaningful comparison and stops the capture.

The optional receipt reads only the world file and layout. Keep its digest independently with the author's record. A checksum can establish that the bytes stayed fixed. It cannot establish when an author first saw a request.

```powershell
python -B benchmarks/spatial08/study.py --panel $worldsOnly --layout $layoutFile --pin-layout $receipt
```

## Capture before scoring

Use a projected public directory produced by [project.py](../semantic08/project.py). The required files are `worlds.json`, `masked.json` and `routes.json`. The archive comparison additionally requires `projection.json` and the exact anonymous `advice08-v1` capture used to create it. Private IDs, out-of-scope choices, original route annotations and archived predictions never enter either worker. Each worker receives only the current utterance, language, action kind, shared noun, approved prefixes, offered labels and the arm's allowed features and cells.

```powershell
$common = @('--panel', $projected, '--layout', $layoutFile, '--receipt', $receipt, '--advice', $anonymousPredictions)
python -B benchmarks/spatial08/study.py @common --capture $newRun
$sha = (Get-Content -LiteralPath (Join-Path $newRun 'seal.json') -Raw | ConvertFrom-Json).rawSha256
python -B benchmarks/spatial08/study.py @common --check $newRun --expected-sha $sha
```

Remove `--receipt` and its value if no receipt was made. Remove `--advice` and its value to omit all archived policies. Without `--layout` and `--receipt` only the label-based worker arm runs. Use the same inputs for every stage. Capture needs a new output directory. Save the printed raw SHA-256 separately **before** releasing the key.

```powershell
python -B benchmarks/spatial08/study.py @common --score $newRun --labels $key --expected-sha $sha
python -B benchmarks/spatial08/study.py @common --check $newRun --labels $key --expected-sha $sha
```

Capture rejects `--labels`. Bare `--check` never opens an answer key or report. Scoring opens the explicit key only after verifying the seal, method and input fingerprints, exact coverage, worker parity, order reversal and policy replay. Each key row must be `[world, lang, text, route, target, group]` aligned with the masked rows. Use `null` or an empty string for a non-preview target. Scoring writes `report.json` once. Later checks with a key compare its bytes with a fresh calculation.

## Fixed choices before seeing outcomes

The projected scopes are authoritative. The only eligible entries are `clarify` with reason `ambiguous` or `no_target` and at least two distinct permitted choices. Every direct grammar preview, cancellation, empty scope and other route remains unchanged. The only action prefixes are `bring`, `拿来`, `递给我`, `inspect` and `检查` in their corresponding language and action. The single common noun comes from the host. No words are mined from requests.

| Arm | Names and features | Coordinates |
| --- | --- | --- |
| `grammar` | Original host decision | Host only |
| `labels` | Current complete public label as one literal feature | Omitted |
| `grid` | Same literal label | Included |
| `aliases` | Authored groups only | Omitted |
| `scene` | Authored groups only | Included |

Compare `grid` with `scene` to isolate the change in vocabulary at fixed geometry. Compare `aliases` with `scene` to isolate geometry at fixed vocabulary. Authored groups replace the single literal label. Neither arm silently tokenizes the public label to manufacture synonyms.

Each observation gets a fresh request, fresh choices, new publications and the existing ballot. An explicit one-family quorum measures the hypothetical suggestion in isolation. The shipped default quorum stays unchanged. Reversing all offered rows must select the same underlying item or abstain again. Each timed call includes binding, publication, voting and the local plan if a vote exists. Separate diagnostic and reversal probes run outside the timer. `--passes` accepts 2–20 timed calls per arm and turn, default 5. Reported p50 and p95 cover eligible trials only. They exclude host sensing, startup and any prior model work.

With an archive, `bge` replays its 7200 floor and 500 margin. `selective` uses the archived review when BGE was uncertain. `hybrid` keeps decisive BGE suggestions and uses `scene` on uncertain rows. `hybrid_selective` reuses an archived review only if both local methods abstain. `agreement` requires the same proposal from both local methods. These are paired counterfactuals. No encoder or language model runs here. The archived review count measures potential dispatches, without estimating savings in time.

## Read the results

`raw.json` contains fingerprints, numeric scope-relative choices, timings and fixed diagnostic codes. A slot of −1 keeps the host outcome. `seal.json` hashes those predictions. In `report.json`, `all` retains all 192 turns and `eligible` reports the reviewable subset. Both include exact route and target matches, requested previews, correct previews, unwanted previews, wrong targets and missed previews. `wrong` is unwanted plus mistargeted. Abstentions remain in the denominator. `flips` separates helpful, harmful and still-wrong changes, including the evidence behind changes in local arms. `capture.coverage` counts abstention reasons, `capture.time` holds timings and `capture.archive` counts conflicts and hypothetical review demand. Language totals and numbered groups reveal no group names or player text.
