# Rain House · What happens when a player interrupts?

[中文](GROUNDED.zh-CN.md) · [Fifth study protocol](../benchmarks/GROUNDED07.md) · [Paired counts](../benchmarks/results/2026-12-14-grounded/paired.csv)

**Grounded prevented the previous action from taking effect in all 272 interruption trials per runtime.** Understanding the new request proved harder. Both runtimes missed 9 of 96 cancellations at the preview stage. Keep confirmation in the host game and require a fresh confirmation for a replacement action.

![First-pass accuracy and cancellation results for Godot and Unity Mono](grounded.svg)

## What the first pass measured

The primary result was **213/320 correct (66.6%)** for offline Godot Grounded. Its 85/160 correct action decisions and 58/64 recognized withdrawals missed the 90% action and 98% withdrawal goals. Overall accuracy also fell short of 90%. Each turn started from a fresh offer in one of two room layouts.

| Offline first pass | Correct / 320 | Actions / 160 | Withdrawals / 64 | Wrong previews | P95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Godot · Scoped | 203 | 79 | 58 | 12 | 0.733 ms |
| Godot · Rules | 211 | 85 | 56 | 11 | 0.652 ms |
| Godot · Grounded | **213** | **85** | **58** | **11** | **0.660 ms** |
| Mono · Scoped | 125 | 47 | 37 | 13 | 0.0604 ms |
| Mono · Grounded | **210** | **83** | **57** | **11** | **0.8537 ms** |

Each Grounded run in this table made five previews for the wrong target and six when no preview was appropriate. Three of those six followed withdrawals. The target was zero wrong previews. Neither runtime executed an unconfirmed action or timed out. Their final decisions differed on [16 of 320 turns](../benchmarks/results/2026-12-14-grounded/unity/comparison.json).

Against Scoped on the same offline Godot turns, Grounded corrected 45 decisions and lost 35 previously correct ones. The exact two-sided McNemar test gave an unadjusted *p* of 0.314. Rules disables the learned speech-role hint. Enabling it corrected just two withdrawals. Grounded scored 213 in [all three Godot configurations](../benchmarks/results/2026-12-14-grounded/summary.json). It dispatched no background work, leaving the 20 ms worker target unmeasured.

Godot measured submission through decision. Unity 2022.3 Windows Mono timed the managed SDK’s `Ask` call. The clocks cover different work. Both Grounded first passes came in below 1 ms at P95. [Three Mono passes per policy](../benchmarks/results/2026-12-14-grounded/unity/summary.json) returned identical decisions across repetitions. The test used no Unity Editor, Play mode, Player, physics or IL2CPP.

## Can the old action still run?

The [separate interruption set](../benchmarks/interrupt07/README.md) contained 176 requests. The harness tried all 176 against an existing preview, then repeated the 96 cancellations after confirmation. Each policy faced 272 trials per runtime. An explicit cancellation was required for recognition credit even if the old action stopped.

| [Interruption results](../benchmarks/results/2026-12-14-grounded/interruptions/summary.json) | Old action took effect / 272 | Cancel at preview / 96 | Cancel after confirmation / 96 | Neutral passed / 48 | Switch passed / 32 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Godot · Scoped | 73 | 86 | 76 | 4 | 29 |
| Godot · Grounded | **0** | 87 | 87 | 48 | 30 |
| Mono · Scoped | 35 | 60 | 61 | 47 | 21 |
| Mono · Grounded | **0** | 87 | 89 | 48 | 30 |

Grounded rejected every old confirmation. Both runtimes fell short of 98% cancellation recognition in both stages. Godot checked motion, inventory and fire state for 240 steps after interruption. Mono exercised confirmation and settlement callbacks. A valid switch required a new preview and a separate confirmation.

## Evidence and limits

AI authors created both sets. No live players took part. The [320-turn set](../benchmarks/holdout07e/README.md) had 160 independently written turns in each language. A subsequent [blind audit](../benchmarks/holdout07e/audit/summary.json) agreed with all 320 intended labels and flagged three ambiguous turns. Changing all three could shift accuracy by at most 0.94 percentage points. The selected mix of requests cannot estimate live-player error rates.

The main freeze was `ac129a0`. After Godot capture, the validator stopped the first Scoped Mono baseline before saving scores because an unknown aside had no voice. Only the validator changed in `90eb0a9`. All six managed passes and the interruption trials ran again with inputs, policies, labels and scoring unchanged. Commit `7eae6a1` preserves the measurements.

## Verify offline

Run from the repository or the extracted Benchmarks kit with Python 3.11+. Fit excludes the evaluation sets. The checks recompute the saved results without loading models or launching an engine.

```sh
python benchmarks/holdout07e/build.py --check
python benchmarks/holdout07e/audit/recompute.py
python benchmarks/interrupt07/build.py --check
python benchmarks/replay07e.py --check
python benchmarks/grounded_chart.py --check
```

The [archived replay](../benchmarks/GROUNDED07.md#replay-the-saved-runs) verifies the recorded SHA-256 hashes and runs the original Godot, Unity Mono, interruption and repeated-request checks in a temporary directory. It uses the measured versions of the UI and SDK. These results describe that historical build.

Run `python benchmarks/replay07e.py --check --require-targets` to enforce the original goals. Grounded and the interruption study missed targets, so this stricter check fails.
