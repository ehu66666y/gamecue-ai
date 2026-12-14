# One BGE query for object descriptions

[Development report](REPORT.md) · [中文实验报告](REPORT.zh-CN.md) · [Method lock](freeze.json) · [Raw evidence](development/raw.json) · [Machine-readable report](development/report.json)

This offline benchmark replays an existing host decision and its exact candidate scope. It can propose one offered item or keep the host decision. It has no game action, permission, confirmation or execution API. The frozen SDK, language parser and previous benchmark stay unchanged.

Run from the repository root with Python 3.11 or later. The read-only check uses the standard library and the checked-in development data. It verifies file hashes, replays the decisions, re-scores all 192 rows, matches the original 128 BGE score vectors and exercises five corrupted traces in memory.

```powershell
python -B benchmarks/semantic08/verify.py --check
```

## What the experiment measures

The public [R worlds](../panels08/R/worlds.json) supply a generic noun, one action and the public item labels in each language. [The earlier capture](../results/2026-12-14-advice08/predictions.json) supplies the grammar outcomes and offered item indices. The encoder worker receives a language, the action, the generic noun, the offered labels, a row index and the user's text. Item IDs, group names, previous scores, reviewer replies and answer keys stay outside the worker.

Only an offered clarification with reason `ambiguous` or `no_target` can change. Every other turn keeps its original route and target. A pass through the model never grants authority to act.

1. Normalize text, strip the declared action and common noun, and remove grammatical filler. For this input format the action vocabulary is `bring`, `inspect`, `拿来`, `递给我` and `检查`. A conservative gate defers empty cues, some indirect or multiple commands, corrections, negations and references to other items. The patterns are incomplete and can also suppress valid requests.
2. For each scope, cache the full and noun-free labels. Split the latter into English terms or Chinese Unicode scalars. Group adjacent terms found in exactly the same subset of offered labels. Skip ubiquitous groups and one-scalar Chinese fragments. Cache up to 12 distinct additional fragments per item. For example, in *red ceramic key* and *red brass key*, the material can become a separate comparison. A different candidate set requires a fresh index.
3. For each retained cue, encode once and compare by cosine. The three scores are full-label similarity, noun-free similarity and the maximum of noun-free and fragment similarities. Rounded units are 1/10,000. Ties and insufficient margins abstain.
4. Keep the host decision on shared literal coverage. For unique coverage, require the noun-free winner to agree at ≥0.50 with a ≥0.02 lead. Coverage uses all retained terms with multiplicity, plus at least one adjacent pair in Chinese.
5. Without literal coverage, require the same winner on all three scores. Full and noun-free scores must each reach 0.50, the maximum must reach 0.60 and each lead must reach 0.05.

**One model family contributes all three measurements.** [The worker](Program.cs#L30) opens one weight file per process and uses the same encoder for indexing and queries. [Measurement](Retrieval.cs#L137) calls `query(cue)` once after veto checks and reuses the vector in every cosine. The maximum even contains the noun-free score. These measurements are correlated and count as a single BGE vote. The language-specific weights never vote together. The experiment uses no generator, second family, broker or external service.

### Comparisons

| Name | Decision |
| --- | --- |
| `grammar` | Original host route and target |
| `raw` | Original command against full label, floor 0.72, margin 0.05 |
| `focus` | Filtered cue against noun-free label, same thresholds |
| `coverage` | Unique literal coverage alone, a model-free diagnostic |
| `literal` | Unique coverage confirmed by the noun-free winner |
| `paired` | Literal branch or agreement of noun-free and maximum scores |
| `guarded` | Full rule above, the primary transfer candidate |

Only `raw` and `guarded` are timed. The other comparisons replay recorded evidence in [audit.py](audit.py). The host decision is the fallback for all policies. A correct result requires the exact route and, for previews, the exact target. The report separates an unwanted preview, a wrong item on a requested preview, and a missed request with no preview.

## Reproduce R on the CPU

A new capture needs Windows x64, .NET 10 SDK and the approved local files. The code checks the SHA-256 of the two BGE-small v1.5 Q8_0 models and the 22 DLLs of the 0.7.0 Unity CPU bundle. [NativeHost.cs](NativeHost.cs#L44) pins expected hashes and verifies ABI 1. The two-thread worker leaves process affinity alone. Build and model run in scratch space. No dependency downloads are required.

| CLI override | Default location |
| --- | --- |
| `--native` | `.artifacts/unity-native-0.7.0/Assets/Plugins/x86_64` |
| `--zh` | `.artifacts/unity-native-0.7.0/Assets/StreamingAssets/gamecue/intent.gguf` |
| `--en` | `.artifacts/fit040/en-Q8_0.gguf` |

```powershell
$m = 'benchmarks/semantic08'
$run = '.artifacts/semantic08/reproduce-R'
python -B "$m/study.py" --test
python -B "$m/study.py" --capture $run
python -B "$m/study.py" --score $run
python -B "$m/study.py" --check $run
```

The synthetic `--test` needs .NET 10 but no weights. Choose a fresh capture directory. The capture writes `raw.json` and `seal.json` before opening a key. The separate scoring command creates `report.json` once. The check replays the score if a report exists. Timing, setup, hardware and timestamp fields naturally vary across runs.

## Apply the frozen method to a new panel

Before viewing a new panel, fix the host recipe, this method hash, the primary `guarded` comparison, room counts and reporting rules. Use unseen rooms and descriptions, independent Chinese and English turns, shared traits, contradictory cues, plausible missing targets and clear requests. Keep the author key separate. Retain all rows in the original order and report both helpful and harmful changes. Keep any later method revisions for another panel.

The following commands use R as a runnable example. For S, point `$masked` at its public `worlds.json` and `masked.json` directory, and `$anonymous` at its matching anonymous advice08-v1 capture. Use fresh names for the projection and result directories. The projection verifies public input hashes, native and BGE hashes, and baseline settings. It copies only the public inputs and writes a grammar/scope projection plus source hashes.

```powershell
$m = 'benchmarks/semantic08'
$masked = 'benchmarks/panels08/R'
$anonymous = 'benchmarks/results/2026-12-14-advice08/predictions.json'
$batch = '.artifacts/semantic08/transfer-input'
$run = '.artifacts/semantic08/transfer-result'
python -B "$m/verify.py" --check
python -B "$m/project.py" --panel $masked --predictions $anonymous --out $batch
python -B "$m/study.py" --transfer $batch --capture $run
python -B "$m/project.py" --panel $batch --predictions $anonymous --verify $run
```

Keep the printed raw SHA-256 and `projection.json` before releasing the key. The last command checks the projected scopes and all rounded raw BGE vectors and selected targets against the anonymous capture. Stop a paired comparison if these differ. The seal is a checksum, so independent retention of the hash matters.

Once the key is released, use its actual path. A transfer check of an already scored run also needs the key.

```powershell
$key = 'benchmarks/panels08/R/cases.json'
python -B "$m/study.py" --transfer $batch --score $run --labels $key
python -B "$m/study.py" --transfer $batch --check $run --labels $key
```

The transfer input uses the same world and masked formats as R. Each row of `routes.json` has `index`, `grammar` with `route`, `reason` and nullable `target`, and `scope` with zero-based offered item indices. An empty scope preserves the host outcome. A direct host preview can carry private candidate IDs. The projection keeps that preview and removes those IDs from the review scope because the baseline never submitted the turn for ranking. Each answer row adds expected route, expected target and group after the three masked fields. All joins verify the original world, language and text.

## Frozen identifiers

The method digest is `4C533FEEE302521E83B8F8381FE233EDC7B9B0D65576D50185993689EE3485AA`. To recompute it, sort the seven source filenames in [freeze.json](freeze.json) by ordinal value. Join lines of filename, one space and uppercase file SHA-256 with LF, with no final LF. Hash those UTF-8 bytes with SHA-256. The projection helper and verification script have separate hashes. The R seal was recorded at 2026-12-14 16:30:03 UTC, before the reference answer join.
