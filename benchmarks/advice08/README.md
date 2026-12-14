# Paired semantic review · 0.8

This benchmark compares local grammar, one conditional BGE vote, selective Qwen review and Qwen review of every eligible turn. Read the [frozen protocol](PROTOCOL.md) for eligibility, labels, timings and scoring. The [bridge tests](../../tests/review_bridge/README.md) cover confirmation, cancellation and permission checks separately. The benchmark never confirms a proposal.

**The bundled 36-row pilot is synthetic development data.** It exercises both languages, both sides of the confidence gate, six rooms and four reference routes. Keep its results separate from any evaluation on independent requests.

## Requirements

For capture use Windows x64, Python 3.10 or later, the .NET 10 SDK and already verified local assets. The Python driver uses only the standard library. It creates an isolated build under `.artifacts/advice08/` with the repository's empty-source `NuGet.Config`, publishes the CPU review host and starts a fresh worker for each language. Only the broker listens on a temporary authenticated IPv4 loopback port. No provider account, installation or download is needed.

| Option | Default under `.artifacts/` | Required contents |
| --- | --- | --- |
| `--assets` | `unity-native-0.7.0/Assets` | [Pinned Win64 CPU runtime](../../docs/LOCAL-REVIEW.md) in `Plugins/x86_64` and the Chinese BGE in `StreamingAssets/gamecue/intent.gguf` |
| `--zh` | The SDK's `intent.gguf` | Optional alternate path to the same Chinese BGE small Q8_0 |
| `--en` | `fit040/en-Q8_0.gguf` | English BGE small Q8_0 |
| `--qwen` | `vendor/qwen2.5-0.5b-instruct-q4_k_m.gguf` | Qwen2.5-0.5B-Instruct Q4_K_M, also shipped as `generate.gguf` |

The runner checks every weight and the complete 22-DLL manifest before inference. Use the exact files specified by the [pinned digests](audit.py). All commands below run from the repository root. Choose a new output directory for every capture.

## Reproduce the pilot

```powershell
python -B benchmarks/advice08/run.py --method
python -B benchmarks/advice08/run.py --pilot --out .artifacts/advice08/my-pilot
python -B benchmarks/advice08/test_audit.py --out .artifacts/advice08/my-pilot
```

`--pilot` first seals the raw predictions, then loads the pilot references. `test_audit.py` uses in-memory mutations to check field projection, missing rows, invalid ranks, altered scores, a changed gate, misaligned labels, false proposals and harmful corrections. It does not rerun the models. If the SDK has changed, add `--snapshot` with the printed isolated build directory to check against the captured sources and binaries.

## Capture before seeing the answers

Use a fresh directory containing only [worlds.json](pilot/worlds.json) and [masked.json](pilot/masked.json) in the documented shapes. Keep [cases.json](pilot/cases.json) with the scorer until the prediction commitment has been recorded independently. The method fingerprint must match [method.sha256](method.sha256).

```powershell
$run = '.artifacts/advice08/paired-run'
$inputs = 'C:\Evaluation\masked'
python -B benchmarks/advice08/run.py --capture --inputs $inputs --out $run
```

Capture writes exactly `predictions.json` and `SHA256SUMS.txt` in the new results directory. Record the printed SHA-256 outside that directory **before** joining labels. A colocated checksum alone cannot establish when predictions were frozen. The separate isolated build contains masked scratch inputs and binaries. Keep it private.

## Audit, then join the reference file

In PowerShell, paste the independently recorded digest at the prompt. The first check reads no references. Release the labels only after it passes.

```powershell
$sha = Read-Host 'Previously recorded predictions SHA-256'
python -B benchmarks/advice08/run.py --check --inputs $inputs --out $run --expect $sha
python -B benchmarks/advice08/run.py --check --inputs $inputs --out $run --expect $sha --cases 'C:\Evaluation\references\cases.json'
```

The default offline audit checks source fingerprints, the recorded DLL manifest and weight identities, canonical bytes, row coverage, language isolation, candidate order, cache state, cosine thresholds, response bindings and the four paired decisions. It requires Python only. Add `--snapshot <isolated-build-directory>` to compare the original source snapshot and rehash its managed files. Add `--check-files` to rehash the installed weights and native DLLs. These checks do not launch model processes. For reproducibility, preserve the exact original input bytes and source revision.

Scoring adds `summary.json`, `review.svg` and `review.zh-CN.svg`. A repeated scored check verifies all three byte for byte. The summary includes the whole dataset, language, world and group breakdowns, paired improvements and regressions, GGUF responses, local fallbacks and observed phase timings. `gguf_reply` includes early abstentions by the local adapter. A selective review count describes which recorded replies that policy used. The measured broker distribution spans all eligible requests. Timing samples vary between runs even when predictions agree.
