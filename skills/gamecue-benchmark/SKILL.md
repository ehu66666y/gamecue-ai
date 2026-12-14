---
name: gamecue-benchmark
description: "Audit saved GameCue AI benchmark results and explain accuracy, wrong actions and latency. Use to verify existing adaptive or field evidence and review a performance claim. 适用于 GameCue 已有测评复核、误动作率与延迟分析。"
---

# Audit GameCue measurements

Start from the requested claim, release and measurement scope. Work read-only from a trusted full GameCue source checkout with Python 3.11+. Distinguish a saved-results audit from a fresh inference run. This workflow requires no model downloads, engine startup or GPU jobs.

## Check the requested evidence

Confirm the corresponding scripts and saved artifacts exist at the requested revision and support `--check`. If unavailable, report the missing prerequisite. Never fall back to running the script without the flag.

For the two 0.7 evaluations, keep the original 1,024 cases separate from the new 320. The second run compares two development builds. Report the profile ablation separately. Use the saved observations.

```sh
python benchmarks/adaptive.py --check
python benchmarks/refinement.py --check
python benchmarks/refinement_report.py --check
```

For a claim based on the 0.6 field evaluation, verify the recorded results, independent recount and chart separately.

```sh
python benchmarks/field.py --check
python benchmarks/field_audit.py --check
python benchmarks/field_chart.py --check
```

Preserve the exit status and first mismatch for each requested check. Leave source data, manifests, charts and prior reports untouched even on failure. Never inspect sealed prompts or labels, launch a blind run, tune on acceptance cases, replace recorded timings or regenerate expected outputs. A new evaluation requires a separate explicitly authorized protocol. For development-only configuration selection use [gamecue-optimize](../gamecue-optimize/SKILL.md).

## Explain what the numbers establish

1. Identify the measured build, model identifiers and precision, device, thread count, warm-up and run count where recorded. Separate unique cases from repeated timing samples.
2. Give numerator and denominator with each rate. Distinguish a wrong proposed action, a missed action, an abstention and an actual game-side execution. Keep the original metric definitions. If the trace stops at a proposal, execution remains unobserved.
3. Report p50 and p95 with units and sample counts where available. Keep immediate routing, deferred review and end-to-end latency separate. Include timeout handling, cache conditions and excluded cases if documented. Never infer rendered FPS from a worker's latency.
4. Compare variants only on matched cases and comparable measurement boundaries. Separate development validation, independent acceptance and historical field results. Report missing data explicitly. Zero observed errors still has a finite sample size.

Return the claim, exact commands and pass/fail status, linked evidence paths, the supporting counts and the narrowest defensible conclusion. A successful recheck supports internal consistency. Independent reproduction requires a separate run on a described machine.
