# Spreading a burst over six ticks

[简体中文](README.zh-CN.md) · [C# and Godot usage](USAGE.md) · [Protocol](PROTOCOL.md) · [First study](../study/README.md)

**With 256 actors the adaptive policy completed all 1,984 non-cancelled requests in time.** The host cancelled the remaining 64 before dispatch. In headless Godot the P99 tick fell from 24.828 ms for immediate dirty updates to 4.174 ms. The P95 rose from 2.114 ms to 3.598 ms. Moving work off a few expensive ticks made the surrounding ticks busier.

The target was eight looks per tick. **The ceiling was 43**, and 88 of 128 ticks used more than eight. Holding the ceiling at eight left 1,120 expired requests. Both queued policies used exactly the original six-tick deadline.

![At 256 actors, adaptive Godot P95 and P99 were 3.598 and 4.174 ms. With a peak of 43 looks it met every active deadline. The fixed ceiling of eight missed 1,120. Both queues had a five-tick P95 wait.](comparison.svg)

## How much work must fit

All 256 actors need a look on tick 0. Ticks 0 through 5 give six chances. Even with 16 pending requests cancelled on tick 1, completing the rest needs at least 40 looks per tick on average across that burst. Without assuming future cancellations the minimum integer ceiling is `ceil(256 / 6) = 43`. The separate no-cancellation test at 42 left four requests unserved.

The host marks a whole actor view dirty. Repeated signals preserve its first deadline. For each deadline the scheduler counts the views due by then and divides by the remaining ticks, rounding up. It uses the largest required rate, subject to the target, ceiling and number waiting. Earlier deadlines run first. Urgency breaks ties. Each call runs a complete, current permission and visibility check for that actor.

### Service

Peak is the maximum number of looks actually dispatched in one tick. Delay and age are simulation ticks. All policies ended with zero pending requests and zero rejected admissions. A stop cancels a request only if it is still waiting. The immediate control finishes before the scheduled stops.

| Actors | Policy | Peak | Ticks above 8 | On time / issued | Cancelled | Expired | Served delay P95 | Known age P95 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | Immediate dirty | 8 | 0 | 64 / 64 | 0 | 0 | 0 | 18 |
| 8 | Ceiling 8 | 8 | 0 | 64 / 64 | 0 | 0 | 0 | 18 |
| 8 | Adaptive | 8 | 0 | 64 / 64 | 0 | 0 | 0 | 18 |
| 64 | Immediate dirty | 64 | 4 | 512 / 512 | 0 | 0 | 0 | 18 |
| 64 | Ceiling 8 | 8 | 0 | 448 / 512 | 16 | 48 | 5 | 23 |
| 64 | Adaptive | 11 | 24 | 496 / 512 | 16 | 0 | 5 | 19 |
| 256 | Immediate dirty | 256 | 68 | 2,048 / 2,048 | 0 | 0 | 0 | 18 |
| 256 | Ceiling 8 | 8 | 0 | 864 / 2,048 | 64 | 1,120 | 5 | 57 |
| 256 | Adaptive | 43 | 88 | 1,984 / 2,048 | 64 | 0 | 5 | 20 |

At 256 actors each quarter of the actor index completed 496 requests under the adaptive policy. None of the 192 continuously active actors missed an entire 32-tick cycle. The longest active gap was 28 ticks, including quiet time between edits. During 6,208 of 31,808 active actor-ticks a room had changed and its view was still awaiting refresh. That includes 861 actor-ticks with no sample since activation, excluded from known age. Never use an older sample to approve a claim while waiting.

### Time spent

Each triplet gives tick P50 / P95 / P99. The planning column measures from entering Step until its first callback, or through return if idle. It includes expiry cleanup, the dirty-set scan and initial dispatch overhead. All of this time, admissions and fresh observations are inside the full tick measurement. The immediate control bypasses Step.

| Actors | Policy | .NET tick µs | Godot tick ms | Godot planning P95 µs | Godot ticks over 1/60 s |
| ---: | --- | ---: | ---: | ---: | ---: |
| 8 | Immediate dirty | 0 / 7.4 / 12.6 | 0.001 / 0.327 / 0.624 | — | 0 |
| 8 | Ceiling 8 | 0.1 / 8.4 / 16.6 | 0.002 / 0.395 / 0.808 | 4 | 0 |
| 8 | Adaptive | 0.1 / 7.2 / 13.2 | 0.002 / 0.357 / 0.667 | 4 | 0 |
| 64 | Immediate dirty | 5.1 / 8.5 / 104.4 | 0.289 / 0.411 / 5.142 | — | 0 |
| 64 | Ceiling 8 | 6.2 / 13.5 / 15.0 | 0.355 / 0.707 / 0.824 | 14 | 0 |
| 64 | Adaptive | 6.1 / 16.9 / 20.7 | 0.358 / 0.899 / 1.109 | 13 | 0 |
| 256 | Immediate dirty | 23.7 / 26.9 / 390.2 | 1.234 / 2.114 / 24.828 | — | 4 |
| 256 | Ceiling 8 | 13.5 / 17.9 / 21.2 | 0.750 / 1.227 / 1.278 | 75 | 0 |
| 256 | Adaptive | 22.5 / 78.6 / 83.9 | 1.181 / 3.598 / 4.174 | 45 | 0 |

At 256 actors the fixed ceiling left up to 192 expired entries to clean in one tick. On ticks with expirations the measured planning interval reached 99 µs in Godot. For adaptive updates a single complete look cost 112 µs at P95 in Godot and 4.2 µs in .NET. These intervals overlap the tick. No .NET arm exceeded 1/60 second.

**Practical choice.** Use immediate dirty updates at eight actors. At 64 this control already kept every tick under 5.2 ms here. Use the 11-look ceiling if bursts cannot fit the rest of your frame. At 256 test the 43-look ceiling only if the game can tolerate up to five ticks of observation delay and has enough time for that many complete views. If the real frame budget permits only eight, reduce simultaneous demand or defer the task explicitly. Keep manual takeover, invalidation and the full set of competing claims independent of this queue.

## Reproduce

Use Python 3.11 at the repository root. A local Godot 4.8 executable and .NET SDK 10 are needed for tests and new measurements. Change the executable path for Linux or macOS.

```powershell
python experiments/coop09/budget/bursts/run.py --check
python experiments/coop09/budget/bursts/tests/test_audit.py
python experiments/coop09/budget/bursts/chart.py --check
python experiments/coop09/budget/bursts/run.py --test --engine .artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe
python experiments/coop09/budget/bursts/run.py --engine .artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe
```

The final command uses a fresh scratch directory. Pass its path to `--check PATH`. Run [chart.py](chart.py) without `--check` to rebuild the SVG from the recorded rows. The runner [wires](wire.py) temporary copies of the same host and sensor probes to these policies. The original study files stay untouched. See [metadata](results/metadata.json), [distributions and accounting](results/summary.json), and raw [.NET](results/dotnet.tsv) and [Godot](results/godot.tsv) rows. The raw timer units come from each port's recorded frequency.

This is an independent comparison on one Windows machine with a 65,536-row integer host index, eight local rows per look, four bursts per policy and 128 measured ticks after warm-up. Rendering, physics, model inference and arbitration were excluded. Both ports matched an independent Python replay on all 1,152 rows each, with no stale callbacks or invalid frames. Times from this run belong with its own control. Future timings can differ.
