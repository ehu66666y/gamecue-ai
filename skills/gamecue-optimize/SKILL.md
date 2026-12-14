---
name: gamecue-optimize
description: "Choose a local GameCue specialist configuration for a game’s latency, memory and action-error budgets. Use to rank measured validation runs or compare approved GGUF encoder combinations on this machine. 适用于端侧模型选型和性能预算。"
---

# Select a GameCue configuration

Run from the GameCue AI repository with Python 3.11+. Preserve explicit user limits. Distinguish a download size cap from peak process memory and a model worker deadline from a whole frame.

## Replay an existing measurement

Use a fresh output path. This example reranks the shipped Windows CPU data and requires no engine or model.

```sh
python tools/gamecue_fit/optimize.py --spec examples/fit/ferry.json --replay examples/adaptive/measurements.json --target-fps 60 --memory-mib 192 --min-accuracy 0.75 --max-wrong-active 0 --out .artifacts/choice
```

Read `recommendation.json`. If `selected` is null, retain the game’s offline fallback and report each blocking constraint. A successful process exit only means the analysis completed. Reranking cannot change the recorded model, device, threads or inference deadline.

## Measure a new configuration

Use the developer’s own spec and trusted local Godot 4.8 executable, native adapter and allowed embedding GGUFs. Check available memory and running jobs before profiling. Keep independent test data and locked acceptance models outside the candidate set. Follow [the profiler workflow](../../docs/ADAPTIVE-FIT.md) for the exact live command.

- Run a hard-label baseline with mix 0 beside the soft-label student. Compare a single encoder, routed pair and explicit review if available. Use the same validation cases and settings.
- Apply all required constraints before suggesting deployment. Compare wrong active proposals, misses, per-language counts, wall and worker P95, observed peak RSS, startup and actual multi-vote samples. Report the CPU, engine, mode and sample count. Treat headless frame intervals as a screening measurement. Measure full gameplay separately on the intended device.
- For a viable live result verify the emitted profile SHA-256 and the ordered model hashes against the installed models. Keep the previous bundle available. Selection confers no authority to change game state, package third-party weights or publish.
