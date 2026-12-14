# What eight observations per tick left unseen

[简体中文](README.zh-CN.md) · [Use the scheduler](../README.md) · [Protocol](PROTOCOL.md) · [Raw measurements](results/)

With 256 actors, updating only edited rooms handled every request. In headless Godot its P95 was **1.549 ms**, but four bursts took longer than a whole 60 Hz frame. The eight-unit queue brought P99 down to **1.226 ms** and completed just **707 of 2,048** requests on time. It rejected 890 at admission, let 435 expire and cancelled 16. The slowest continuously active actor went **123 ticks** without a fresh look.

Start by measuring which rooms really changed. Keep a separate plan for simultaneous changes. An eight-unit limit admits at most 48 complete looks in six ticks. No ordering rule can fit a 256-actor burst into that allowance. The [separate burst experiment](../bursts/README.md) tests a higher ceiling.

## Service and freshness

One complete look costs one unit. The bounded arm uses eight units per tick, 64 queue slots and an exclusive six-tick deadline. Expired dequeues also consume units. Drops had no retry. The control arms served every logical request in its arrival tick. All three arms had zero pending requests at the end.

| Actors | On time | Full | Expired | Cancelled | Delay P50 / P95 / P99, served only | Known sample age P95 | Active actor-ticks awaiting a fresh view |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 64 / 64 | 0 | 0 | 0 | 0 / 0 / 0 | 18 | 0 / 1,002 |
| 64 | 448 / 512 | 0 | 48 | 16 | 0 / 5 / 5 | 23 | 1,230 / 7,952 |
| 256 | 707 / 2,048 | 890 | 435 | 16 | 2 / 5 / 5 | 61 | 20,870 / 31,808 |

Delay and age are simulation ticks. At 256 actors, 7,546 active actor-ticks had no sample since activation. They are included in the unrefreshed count and excluded from the known-age distribution. An unchanged room can have an older sample without a missed update. The dirty-only arm reached 18 ticks at P95 and missed no edits.

The bounded arm completed 173, 183, 177 and 174 requests respectively in actor ranges 1–64, 65–128, 129–192 and 193–256. Everyone got at least one look. **184 of 192 continuously active actors** went at least one entire 32-tick cycle without any look. At 64 actors each quartile completed 112 requests and nobody missed a full cycle. Rotating the starting index spread the loss across peers.

The separate [queue test](../tests/BudgetTests.cs) keeps 256 routine requests continuously valid alongside a perpetually urgent peer, with room for all 257. With one unit per tick, routine actor 1 runs on tick 3 and actor 256 on tick 1,023 in both ports. That property applies only to admitted, unexpired work.

## First capture

Each triplet gives P50 / P95 / P99 per simulation tick, including idle ticks. Per-look P95 includes the local scan, fresh descriptors, sight evidence and Perception.sample. These costs are already inside the tick. The last column counts Godot ticks longer than 1/60 second out of 128. All .NET arms had zero. Very short idle steps can fall below the timer resolution.

| Actors | Update | .NET tick µs | Godot tick ms | Per-look P95 µs, .NET / Godot | Godot over |
| ---: | --- | ---: | ---: | ---: | ---: |
| 8 | All | 11.9 / 13.9 / 14.4 | 0.621 / 0.758 / 0.943 | 2.8 / 103 | 0 |
| 8 | Dirty | 0 / 6.8 / 12.9 | 0.001 / 0.520 / 0.972 | 2.9 / 163 | 0 |
| 8 | Bounded | 0 / 6.8 / 13.0 | 0.003 / 0.582 / 1.110 | 2.8 / 165 | 0 |
| 64 | All | 97.3 / 121.6 / 141.4 | 5.124 / 7.717 / 7.873 | 3.1 / 133 | 0 |
| 64 | Dirty | 5.0 / 8.3 / 104.2 | 0.312 / 0.553 / 7.695 | 2.9 / 160 | 0 |
| 64 | Bounded | 6.0 / 14.0 / 15.7 | 0.538 / 1.125 / 1.477 | 2.9 / 165 | 0 |
| 256 | All | 265.1 / 440.9 / 759.1 | 20.067 / 22.041 / 27.842 | 1.6 / 109 | 128 |
| 256 | Dirty | 16.6 / 24.6 / 270.7 | 1.262 / 1.549 / 20.515 | 2.1 / 105 | 4 |
| 256 | Bounded | 13.5 / 19.8 / 21.2 | 0.762 / 1.043 / 1.226 | 3.1 / 114 | 0 |

The [host index](PROTOCOL.md) contains 65,536 integer rows. Four actors share each occupied cell. A look scans all eight local rows. At 256 actors only 512 rows belong to occupied cells. The test includes stop and resume, changed generations, occlusion, permission changes and competing candidates. It excludes building the index, rendering, physics, inference and claims. It measures one Windows machine running .NET 10 and headless Godot 4.8. The sample is a single run with four bursts per arm. A real game must include its sensors, host invalidation, arbitration and remaining frame work.

## Reproduce and inspect

From the repository root, use Python 3.11. Only a new measurement requires .NET 10 and a local Godot 4.8 executable. Replace the engine path for Linux or macOS.

```powershell
python experiments/coop09/budget/study/run.py --check
python experiments/coop09/budget/study/run.py --engine .artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe
```

The second command writes a new scratch directory under `.artifacts/coop09-budget`. Pass it to `--check PATH`. Add `--smoke` for a short calibration. Recorded evidence stays in place.

[Metadata](results/metadata.json) records the platform, timer frequencies and SHA-256 hashes. The [summary](results/summary.json) includes per-actor-range coverage, burst outcomes and queue counts. In [dotnet.tsv](results/dotnet.tsv) and [godot.tsv](results/godot.tsv), `tick_time` and `look_times` are native timer counts, `served` lists actor and original enqueue tick, `units` and `step_expired` cover that step, and queue counters are cumulative within the arm. Independent Python replay matched all 1,152 rows per port, including the event schedule, ordered actor dispatches, filtered-view and state checksums. Neither probe reported a stale callback or invalid frame. Correct checks on the looks that ran do not recover observations that never ran.
