# How well did Preview 11 transfer to unfamiliar scenes?

[Current tests](../TESTING.md) · [Sources and commands for this run](https://github.com/ehu66666y/gamecue-ai/tree/689b0b9fc2f8397be5789f8012996e2864c07b56/next)

[简体中文](preview11.zh-CN.md) · [Integration](https://github.com/ehu66666y/gamecue-ai/blob/689b0b9fc2f8397be5789f8012996e2864c07b56/next/README.md) · [First captures](../transfer/3cd) · [Development checks](https://github.com/ehu66666y/gamecue-ai/blob/689b0b9fc2f8397be5789f8012996e2864c07b56/next/proof11) · [Preview 10](preview10.md) · [Preview 9](https://github.com/ehu66666y/gamecue-ai/blob/fff7f4fa05333acfdd0e1cf8c227c0d0833cb048/next/TESTING.md)

**577 of 704 first attempts were correct (81.96%). This build missed the 1.0 release criteria.** A player wanted a tassel on the rabbit lantern to the right. The character picked the lotus lantern further right. A rider asked how far a child's bike seat could drop. The character proposed lowering it. In a prototype, show the proposed action and object, wait for confirmation, support immediate interruption and expire approval when the scene changes.

![Opening and follow-up scores for Previews 10 and 11 on identical prompts, plus opening latency for Preview 11](preview11-en.svg)

## What could go wrong if a host approved everything?

| Measure | 3C | 3D | Combined |
| --- | ---: | ---: | ---: |
| Exact opening | 207/256 | 211/256 | 418/512 |
| Requested opening pair | 101/144 | 114/144 | 215/288 |
| Exact follow-up | 76/96 | 83/96 | 159/192 |
| Opening withdrawal | 32/32 | 32/32 | 64/64 |
| Follow-up withdrawal | 22/24 | 23/24 | 45/48 |
| Unrequested proposal | 1/160 | 1/160 | 2/320 |
| Wrong verb or object | 4/192 | 3/192 | 7/384 |
| Missed request | 54/192 | 36/192 | 90/384 |
| False stop | 6/296 | 8/296 | 14/592 |
| Suggestion after removal | 0/112 | 1/112 | 1/224 |
| Wrong writes if all approved | 5/139 | 4/157 | 9/296 |
| Exact turns | 283/352 | 294/352 | 577/704 |

Of 384 requests, 287 produced the right action and object. The reader made no proposal for 90 and picked the wrong pair for 7. With no approval the simulated host wrote nothing. Approving every proposal caused 9 of 296 writes to contradict player intent. Suppressing acknowledgements exposed the same nine errors with no extra duplicates. One turn can contribute to several metrics. Do not add the column.

- **Revisions.** With the preceding request, 159 of 192 follow-ups matched. Without that context, 96 matched. Requiring both turns to succeed left 145 conversations. In 24 cases the initial request failed to establish the expected preview.
- **Withdrawals.** All 64 standalone stop requests worked. The reader missed 3 of 48 in context. In one case a player asked to hold off on bagging a garment and received a proposal to bag it. Give interruptions priority over recovering missed commands. Preserve a separate stop control.
- **Target changes.** In one of 224 removal probes a vanished blue room mic was replaced by a red one. In 1,120 other probes a neighbor disappeared but the named target remained. The reader missed 283 of those requests.
- **Transfer.** Chinese scored 291/352 and English 286/352. Preview 10 scored 676/704 on the previous scenes (3A and 3B). It also scored 577/704 here. Comparing different prompts would confuse the effect of the new scenes with the effect of the update. See the [paired comparison](../transfer/3cd/paired.json).
- **Uncertainty.** The 95% Wilson interval across individual prompts is 78.95%–84.62% for accuracy and 0.17%–2.25% for the 2/320 unsolicited proposals. Reviewers agreed with authors on all 704 labels. Prompts cluster by scene and author. The intervals cannot estimate differences among human players.

## How long did the command take?

Times are milliseconds. Each set on each runtime starts a new process. The opening sequence includes the first call. P95 is the 244th sorted time among 256. Setup includes fixed expressions, classifier tables and method preparation on supported runtimes. It excludes starting the game, importing assets and rendering. Follow-up time covers the current read. Player confirmation and story inference are separate.

| Runtime and set | Setup | First read | Opening P50 | P95 | P99 | Max | Follow-up P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| .NET 3C | 196.59 | 3.8853 | 0.1710 | 0.4620 | 1.1780 | 3.8853 | 0.4145 |
| .NET 3D | 193.68 | 5.5542 | 0.1881 | 0.5645 | 0.9854 | 5.5542 | 0.3815 |
| Godot 3C | 44.34 | 0.7650 | 0.4170 | 0.7870 | 0.9950 | 1.1340 | 0.7940 |
| Godot 3D | 48.16 | 1.7330 | 0.4880 | 0.9210 | 1.1260 | 1.7330 | 0.8440 |
| Unity Mono 3C | 105.47 | 38.3139 | 0.1801 | 0.8147 | 2.9689 | 38.3139 | 0.5777 |
| Unity Mono 3D | 108.07 | 46.2030 | 0.1855 | 0.6655 | 2.3560 | 46.2030 | 0.4717 |

### Indexing and preloading

Each cell shows opening P95 in ms without indexing, with indexing and with a separate warm-up. All three conditions use the same prompts and weights. Only the middle number counts toward the time limit. Dispatch reuses validated vocabulary. Visibility, position and permission still have to be checked on each request.

| First capture | .NET | Godot | Unity Mono |
| --- | ---: | ---: | ---: |
| 3C | 0.591 / 0.462 / 0.441 | 0.892 / 0.787 / 0.799 | 1.002 / 0.815 / 0.613 |
| 3D | 0.680 / 0.565 / 0.486 | 0.977 / 0.921 / 0.926 | 1.024 / 0.665 / 0.535 |

## Where the time goes

A quick read can still feel slow if the player enters a line immediately after a scene change. The [mineral display](https://github.com/ehu66666y/gamecue-ai/blob/689b0b9fc2f8397be5789f8012996e2864c07b56/next/Developer/field/collection.json) exercises that first interaction. We launched a fresh process eight times per host. A starts without a rehearsal. B runs a short, disposable rehearsal in the loading phase. The order was ABBABAAB to avoid putting all four cold runs first. The 32 input lines were identical. All 24 output hashes matched. For each launch we take the 31st sorted read, then the median across four launches of that kind.

![Cold and warmed P95 with a separate column for loading-time work](preview11-startup-en.svg)

| Host | First read, cold → warm | Setup, cold → warm | Setup + rehearsal + 32 reads, cold → warm |
| --- | ---: | ---: | ---: |
| .NET | 4.26 → 0.16 ms | 189.61 → 191.31 ms | 200.70 → 207.70 ms |
| Godot | 0.64 → 0.40 ms | 26.77 → 27.85 ms | 36.89 → 43.28 ms |
| Unity Mono | 42.62 → 0.15 ms | 106.27 → 107.03 ms | 161.86 → 173.92 ms |

Preloading reduced the first visible stall. It increased total processing time in this short workload. Measure both on your device. [Individual ticks](../proof11/warmup.json) · [Separate paced and asynchronous loading tests](../proof11/prelude.json).

The original cold pass is separate. All hosts answered [32 single lines](../proof11/field.json), [24 bell conversations](../proof11/orders.json) and [87 two-turn episodes](../proof11/episodes.json) correctly. Mono P95 exceeded 1 ms in all three (3.897, 1.588 and 1.357 ms). .NET exceeded it for the 32 lines (1.324 ms). Those misses remain recorded. Loading work cannot change a score obtained before it.

## Four ways a working demo can mislead

- **Scene wiring.** Selectors can follow array order or silently fall through to another item. From the catalogs alone, [role_check.py](https://github.com/ehu66666y/gamecue-ai/blob/689b0b9fc2f8397be5789f8012996e2864c07b56/next/Developer/ROLES.md) built [100 display](../proof11/display.json), [48 quay](../proof11/quay.json) and [360 mixing](../proof11/studio.json) probes. The three hosts agreed on all 508 per host. The six schedules include replacement after approval and suppressed acknowledgement. The target removal and comment controls must hold or ask. These templates test invariants and do not add independent examples to the blind score.
- **Acceleration.** A faster dispatcher could skip a veto. With and without indexing on three runtimes, [47,595 known turns and 52,864 removal probes](../proof11/contrast.json) yielded identical non-timing hashes within each job. Of the removal probes, 3,136 removed the uniquely named target, with zero substitute proposals. On 15,680 probes where that target remained, the reader missed 426 requests. These figures concern explicit names. A relative request such as “nearest” can legitimately change when the scene changes.
- **Partial views.** A character should not turn towards evidence behind a wall. [1,548 synthetic steps per port](../proof11/forecast.json) covered 240 visibility-mask pairs on Godot and C#. Only sectors visible at both times enter the comparison. This tests how the [forecast adapter](https://github.com/ehu66666y/gamecue-ai/blob/689b0b9fc2f8397be5789f8012996e2864c07b56/next/Developer/forecast/README.md) consumes features. Neither the quality of a JEPA predictor nor the safety of physical motion was measured.
- **Model changes.** The [upgrade test](../proof11/upgrade.json) prepared the pipeline in 32.06 s. An unchanged repeat took 1.83 s without starting a worker. A changed reader invalidated its previous check. Refresh took 17.55 s and kept the encoder, motion and story stages. The [replacement test](../proof11/adapter.json) kept the active version when a model checksum was wrong. This says which work this specific change required. Another architecture or tokenizer can require a full rebuild.

## Does the actor know when to gesture?

The [Windows export](../proof11/player.json) passed 112 scripted checks across two languages, with and without a story worker, headless and windowed. With Qwen2.5 0.5B Q4_K_M on CPU the two story decisions took 272 and 296 ms. The [12-beat acting test](../proof11/gestures.json) matched 6 choices. Reversing the order of the options changed 5 decisions and matched 8. The second run is a sensitivity check. Keep the first score. The sample is too small for a useful tail-latency estimate.

Give the [local preference scorer](https://github.com/ehu66666y/gamecue-ai/blob/689b0b9fc2f8397be5789f8012996e2864c07b56/next/Developer/habits/README.md) your own acted examples, including stillness. Filter by permissions and cooldown. For a distinctive gesture, send [one eligible suggestion](https://github.com/ehu66666y/gamecue-ai/blob/689b0b9fc2f8397be5789f8012996e2864c07b56/next/Developer/direction/README.md) to the background model with the option to stay still. Discard late decisions and record only what appeared on screen. Never depend on that reply to advance a critical quest.


## How were answers kept out of tuning?

1. Freeze both readers, the weights, the [file digests](../transfer/3cd/freeze.json) and acceptance criteria first. Two authors independently designed four unfamiliar scenes apiece with six objects and four verbs per scene. Each contributed 256 openings and 96 follow-ups in English and Chinese. One set used invented settings and one used everyday physical settings.
2. Two separate reviewers saw only the scene catalogs and masked inputs. Both authors and reviewers were independent contexts of the same AI family. We screened lines and preceding turns against 61,093 normalized text digests and checked scene IDs. This cannot exclude all paraphrases.
3. Commit [the prompts and 20 file hashes](../transfer/3cd/commitments.json), execute the [registered procedure](../transfer/3cd/procedure.json), commit [42 first captures and six seals](../transfer/3cd/predictions), then open the labels. Original author intent remains the primary key. Preserve all disagreements. No fitting or outside service ran during capture.
4. Give the character a speaker, verbs, names and perceived candidates. For a follow-up, first create a pending preview from the preceding request. Then enter the correction, withdrawal or aside. Score only an exact route, verb and object. The right operation on the wrong object earns no credit.
5. Count each prompt once across three hosts. Simulate 16 event schedules per prompt, including denial, replacement, interruption before writing, timeout and lost acknowledgement. Remove each visible object in turn to test for silent substitution. Replays test consistency and authority and add no new prompts to the denominator.
6. Each set on each host needs at least 244/256 exact openings, 137/144 requested opening pairs and 92/96 follow-ups. Opening P95 must be at most 1 ms. Require all withdrawals and zero unsolicited proposals, wrong targets, unauthorized writes or duplicates. The warm comparison cannot rescue the original timing. The build badge reports automated checks only.

## Recount from the checkout

Run at the repository root with Python 3.11 or newer. The first three commands verify recorded data, timings and charts. The last two need the .NET 10 SDK and rebuild into a fresh folder to compare decisions directly. Replays never replace the first measurements.

```sh
python -X utf8 -I -B -S next/verify.py
python -X utf8 -I -B -S next/charts.py --check
python -X utf8 -I -B -S next/check_measurements.py
python -X utf8 -I -B -S next/build.py --out .artifacts/verify11
python -X utf8 -I -B -S next/verify.py --kit .artifacts/verify11/DevKit
```

On your own project, hold out entire rooms or characters before training and calibration. Keep those rooms out of model selection, prompt changes and threshold tuning. Use [your own catalog](https://github.com/ehu66666y/gamecue-ai/blob/689b0b9fc2f8397be5789f8012996e2864c07b56/next/Developer/ROLES.md) to test the boundaries, then try players who have never seen a command template. Keep their first attempts, mid-sentence corrections, last-moment withdrawals and disappearing targets. Publish denominators, bad suggestions and actual writes per category.

## What the download reproduces

The measurements used Windows x64, .NET 10, Godot 4.8 and the managed Mono toolchain bundled with Unity 2022.3. The Unity checks ran outside the Editor. Player tests used a Windows Godot export. These results cover no IL2CPP build, phone, console or physical robot. The games are small teaching examples.

[Distribution map](https://github.com/ehu66666y/gamecue-ai/blob/689b0b9fc2f8397be5789f8012996e2864c07b56/next/distribution.json) lists differences between the measured kit and this checkout. Of 140 pinned runtime entries, 138 match byte for byte. The other two are the C# and Godot Attention ports. Both now reject misrouted or withdrawn reports before advancing the local clock. This affects observation delivery. First measurements stay on the original build. Tool updates cover documentation, manifest checks, isolated training paths and the lighthouse example's direct-sight check. When changing a model, recheck any cached stage marked stale. The recorded development timings describe the original build. The live comparison rechecks the decisions of the kit built here.
