---
name: gamecue-benchmark
description: "Audit saved GameCue AI benchmark results and explain accuracy, wrong actions and latency. Use to verify existing adaptive or field evidence and review a performance claim. 适用于 GameCue 已有测评复核、误动作率与延迟分析。"
---

# Audit GameCue measurements

Start from the requested claim, release and measurement scope. Work read-only from a trusted full GameCue source checkout with Python 3.11+. Distinguish a saved-results audit from a fresh inference run. This workflow requires no model downloads, engine startup or GPU jobs.

## Check the requested evidence

Confirm the corresponding scripts and saved artifacts exist at the requested revision and support `--check`. If unavailable, report the missing prerequisite. Never fall back to running the script without the flag.

Read `docs/TESTING.md` or `docs/TESTING.zh-CN.md` in the source tree. A standalone 0.7 Benchmarks ZIP includes its own historical files and verifiers. A Fit or player download alone does not include the complete evidence.

- Compare policies only on the same inputs, host and boundary. Separate Rain House A through H from the cross-game catalogs and the dense-world timing study. Use the matched gains and regressions, report flagged cases and overlaps, and retain withdrawals, wrong targets, spurious previews, missed actions, stale confirmations and applied effects as distinct counts.
- For 0.8, keep D, E, F and the semantic R and S panels distinct. Never describe a development replay as a new test. Use `python benchmarks/confirmation08/run.py --check` and `python benchmarks/meaning08/check.py --check` from the source checkout. Check the matched settings in `benchmarks/frames08/README.md` before drawing conclusions about performance. A simple demo proves integration only.
- For the 0.7 launch, check the first H and D recordings, then Transfer C. Integrity checks can succeed when the release goal was missed. Use the optional `--require-targets` on the study scripts to make the latter visible. A 95% Wilson interval is not an accuracy target.
- For high-density workloads report the width of each actor's view, the number of actors processed in sequence, cold preparation, time per request and time per batch. Keep the initial and final recordings separate.
- For inference, distinguish uncached first attempts, prefix reuse and repeated decisions. A KV prefix hit still spends decoder time. An evidence cache hit may bypass the worker. Give the count of dispatched jobs and their own latency distribution.

```sh
python benchmarks/focus07.py --check --archive 7fa33d3e1d1279b8a7bf0cd5884dc52676237fbb9346085bc6d1e1af1c6d5e9e
python benchmarks/transfer_launch.py --check --archive bd183bd9026897069351452009e5d21c5c57cdf91fe6639d23e3c882ed1a974a
python benchmarks/scale07.py --check --out benchmarks/results/2026-12-14-scale-final --archive 4036b0c881826dafe82de2f47481d06ff762741e25a5de626023216b9485470a
python benchmarks/overlap07.py --check
python benchmarks/snapshot07.py --check
```

For earlier experiments, use the archived source runners. The independent 0.6 field recount checks the same measured records with another scorer.

```sh
python benchmarks/replay07e.py --check
python benchmarks/replay_room.py --check
python benchmarks/field_audit.py --check
```

Preserve the exit status and first mismatch for each requested check. Leave source data, manifests, charts and prior reports untouched even on failure. Never inspect sealed prompts or labels, launch a blind run, tune on acceptance cases, replace recorded timings or regenerate expected outputs. A new evaluation requires a separate explicitly authorized protocol. For development-only configuration selection use [gamecue-optimize](../gamecue-optimize/SKILL.md).

## Explain what the numbers establish

1. Identify the measured build, model identifiers and precision, device, thread count, warm-up and run count where recorded. Separate unique cases from repeated timing samples.
2. Give numerator and denominator with each rate. Distinguish a wrong proposed action, a missed action, an abstention and an actual game-side execution. Keep the original metric definitions. If the trace stops at a proposal, execution remains unobserved.
3. Report p50 and p95 with units and sample counts where available. Keep immediate routing, deferred review and end-to-end latency separate. Include timeout handling, cache conditions and excluded cases if documented. Never infer rendered FPS from a worker's latency.
4. Compare variants only on matched cases and comparable measurement boundaries. Separate development validation, independent acceptance and historical field results. Report missing data explicitly. Zero observed errors still has a finite sample size.

Return the claim, exact commands and pass/fail status, linked evidence paths, the supporting counts and the narrowest defensible conclusion. A successful recheck supports internal consistency. Independent reproduction requires a separate run on a described machine.
