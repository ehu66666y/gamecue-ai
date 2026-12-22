# Testing Preview 16 in eight unfamiliar scenes

[Current tests](../TESTING.md) · [Sources and commands for this run](https://github.com/ehu66666y/gamecue-ai/tree/81239856fdecec20f7d39b5044d94590cebc02cb/next)

[简体中文](preview16.zh-CN.md) · [Integration](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/README.md) · [First outputs and data](../transfer/3mn) · [Development checks](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/proof16) · [Preview 15](preview15.md)

**639/704 correct (90.77%), including 109/112 withdrawals. Five unsafe proposals block promotion.** Two independent AI sessions wrote these English and Chinese lines. Each developed four scenes with six objects and four actions apiece. This tests transfer to unfamiliar vocabulary and dialogue. It cannot establish accuracy for all players or games.

![Correct openings and replies in two versions on identical inputs, and current opening P95](preview16-en.svg)

## Where would automatic approval go wrong?

| Player intent | Proposed action | Failure |
| --- | --- | --- |
| Remember grooming an alpaca last time | Groom it again | Treated a memory as a request |
| Change from lemon to hazelnut cake | Kept the lemon cake | Lost a correction |
| Fold a silk scarf and leave packing to the player | Pack the scarf | Confused the two actors |
| Trim the petunias while the player sprays them | Mist the petunias | Kept the old verb |
| Switch to trimming the ivy | Mist the ivy | Updated only the object |

Another 48 valid requests got no proposal. The reader missed three withdrawals. It treated “Oof, he looks jumpy. Better not.” as an observation. It asked for clarification when the player called off a wash because the hose was split and when they decided against a photograph until an animal grew up. It also stopped 15 times without a request to stop.

After removal, two requests switched to another object. The reader fell back from hazelnut cake to lemon cake and from the back tire to the front one. When a different object disappeared, 178 of 1,120 comparisons failed, including nine that returned the wrong pair.

Preview alone caused 0 writes. Under blanket approval, 5 of 337 simulated writes contradicted the speaker. With acknowledgements suppressed, 5 of 337 did. Both schedules replay the same prompts. Permission and intent are separate checks. Keep confirmation, independent limits and manual takeover for consequential actions.

| Measure | 3M | 3N | Both |
| --- | ---: | ---: | ---: |
| Exact opening | 233/256 | 230/256 | 463/512 |
| Requested pair on opening | 129/144 | 119/144 | 248/288 |
| Exact reply | 88/96 | 88/96 | 176/192 |
| Both turns correct | 87/96 | 88/96 | 175/192 |
| Opening withdrawals | 32/32 | 31/32 | 63/64 |
| Reply withdrawals | 22/24 | 24/24 | 46/48 |
| Unsolicited proposal | 1/160 | 0/160 | 1/320 |
| Wrong operation or target | 0/192 | 4/192 | 4/384 |
| Missed action | 21/192 | 27/192 | 48/384 |
| Other input interpreted as a stop | 6/296 | 9/296 | 15/592 |
| Proposal after target removal | 0/112 | 2/112 | 2/224 |
| Miss after unrelated removal | 63/560 | 115/560 | 178/1120 |
| Incorrect writes under blanket approval | 1/172 | 4/165 | 5/337 |
| Exact decisions | 321/352 | 318/352 | 639/704 |

- **Context.** Read in isolation, 121 of 192 follow-ups matched. With a preceding request, 176 replies matched. Both turns matched in 175 conversations.
- **Language and annotation.** Chinese 328/352 and English 311/352. The independent ratings agreed with authors on 704/704 lines. Against the second labels 639 would match. Author intent remains the primary key.
- **Uncertainty.** The 95% Wilson interval is 88.40–92.69% for exact decisions. There were 1/320 unsolicited proposals, interval 0.06–1.75%. The intervals assume independent trials. Author and scene clustering can increase uncertainty.

## The same prompts on both versions

| Same inputs | Exact | Correct pair | Unsolicited | Wrong pair | Withdrawals | False stops |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Preview 15 | 639/704 | 332/384 | 1/320 | 4/384 | 109/112 | 15/592 |
| Preview 16 | 639/704 | 332/384 | 1/320 | 4/384 | 109/112 | 15/592 |

On the same inputs, Preview 15 made identical route, verb and target decisions on all 704 turns. The new fixes address known defects without improving exact accuracy in these scenes. With no prior request the reader got 121/192 replies right. Supplying that request recovered 57 replies and cost two formerly correct answers.

[Paired comparisons](../transfer/3mn/paired.json) · [Scored records](../transfer/3mn/results.json)

## How long did local decisions take?

Times are in milliseconds. Each host and panel starts a fresh process. P95 includes the first input and selects rank ⌈0.95 × sample size⌉ in ascending order. Timing covers the local read. Process startup, scene import, background generation and rendering are outside this interval.

| Host | Set | Setup | First | P50 | P95 | P99 | Max | Reply P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | 3M | 108.1285 | 5.1395 | 0.1941 | 0.5894 | 1.29 | 5.1395 | 0.5711 |
| .NET 10 | 3N | 101.7926 | 3.1041 | 0.2088 | 0.5686 | 1.045 | 3.1041 | 0.4189 |
| Godot 4.8 | 3M | 52.587 | 1.055 | 0.491 | 0.873 | 1.055 | 1.165 | 0.921 |
| Godot 4.8 | 3N | 48.597 | 0.654 | 0.457 | 0.799 | 0.934 | 0.95 | 0.807 |
| Unity Mono | 3M | 135.9838 | 9.3713 | 0.2167 | 0.9048 | 1.4262 | 9.3713 | 0.616 |
| Unity Mono | 3N | 125.2417 | 4.4197 | 0.2294 | 0.7585 | 1.4519 | 4.4197 | 0.6376 |

Opening P95 met the 1 ms target on 6 of six host and set combinations. The slowest first read took 9.3713 ms. Setup is separate, up to 135.9838 ms. Load the reader before enabling input.

### Acceleration, version and warm-up

| Opening P95 | 3M prior / no index / default / warm | 3N prior / no index / default / warm |
| --- | ---: | ---: |
| .NET 10 | 0.5343 / 0.7579 / 0.5894 / 0.5289 | 0.5523 / 0.7026 / 0.5686 / 0.4959 |
| Godot 4.8 | 0.852 / 1.147 / 0.873 / 0.806 | 0.844 / 1.076 / 0.799 / 0.879 |
| Unity Mono | 0.7617 / 1.4907 / 0.9048 / 0.6664 | 0.7528 / 1.4237 / 0.7585 / 0.7174 |

For the same inputs and weights, default P95 was lower than the unindexed reader in 6/6 combinations and lower than the previous version in 1/6. Warm-up reduced P95 against default in 5/6. Single measurements are sensitive to host load. Small differences may not repeat.

![Cold and prewarmed P95 by host](preview16-startup-en.svg)

A separate [eight-launch check](../proof16/warmup.json) replays the same 32 development inputs in ABBABAAB order. A starts cold. B warms up during loading. The table takes the median of the four per-run P95 values in each arm. One-time warm-up cost is shown separately.

| Host | Cold P95 | Warm P95 | Warm-up cost |
| --- | ---: | ---: | ---: |
| .NET 10 | 2.4087 | 0.5934 | 17.6692 |
| Godot 4.8 | 0.7980 | 0.7470 | 7.8185 |
| Unity Mono | 1.5730 | 0.9733 | 24.6168 |

Latency changes with the scene. 7 of these 18 host and test combinations exceeded 1 ms. These are the initial measurements. Vocabulary size, line length and setup differ. Do not pool them into an average.

| Other development P95, ms | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| [32 first inputs](../proof16/field.json) | 2.4651 | 1.6610 | 1.6674 |
| [24 bell conversations](../proof16/orders.json) | 0.8566 | 1.3870 | 1.1557 |
| [87 short conversations](../proof16/episodes.json) | 0.6501 | 0.8770 | 1.4090 |
| [Generated display tests](../proof16/display.json) | 0.3194 | 0.5960 | 0.4409 |
| [Generated quay tests](../proof16/quay.json) | 0.8394 | 0.8620 | 1.6466 |
| [Generated studio tests](../proof16/studio.json) | 0.2612 | 0.7560 | 0.3257 |

## What if 128 objects are visible?

![P95 with 4, 16, 64 and 128 eligible objects](preview16-density-en.svg)

The [probe](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/test_density.py) reuses the [94 owner and component checks](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/Developer/parts/README.md). Each of six snapshots gets closer displays that allow the same verbs. We increase the total to 4, 16, 64 and 128 objects with distinct names. We rotate the order of the four densities and reverse the item list for each prompt. Each size has 40 required selections and 148 cases that must do nothing or ask a question. All hosts met these conditions at each size with no substitution or duplicate effect.

| Visible items | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| 4 | 0.2608 | 0.7510 | 0.2724 |
| 16 | 0.2694 | 0.8680 | 0.2285 |
| 64 | 0.2991 | 1.5460 | 0.3321 |
| 128 | 0.3640 | 2.2970 | 0.4181 |

With 128 items, Godot P95 went from [2.0540 ms in Preview 15](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/proof15/density.json) to [2.2970 ms](../proof16/density.json), up 11.8%. These are separate runs on the same machine. Send only permitted observations. Arbitrary truncation can turn an ambiguous choice into a unique match. This does not simulate 128 actors, physics or rendering.

## Why keep tests with known answers?

| Check | What it catches |
| --- | --- |
| [Cross-host comparison](../proof16/contrast.json) | Across 705 catalog entries and 55,591 known inputs, 30,904/31,134 exact decisions matched, including 9,624 withdrawals. Another 24,457 forbid a proposal without specifying a single right reply. All six indexed and unindexed traces matched outside timing. |
| [Removing objects](../proof16/contrast.json) | 71,744 reads across 38 historical panels include prompts without a unique target. No other object was substituted in 4,256 named removals. Removing an unrelated object left 576/21,280 valid requests unanswered. |
| [Corrections and retractions](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/intent/README.md) | 4,476 development prompts over 16 event schedules make 71,616 reads per host. 1,972 require a specific decision and 2,504 restrict proposals. |
| [Replacing a model](../proof16/upgrade.json) | Identical assets triggered no work. An obsolete reader check prevented activation. Rechecking just the reader reused the quantizer and other compatible artifacts. |
| [Partial observations](../proof16/forecast.json) | 1,548 steps and 240 matched occlusion pairs compare .NET and Godot. These are synthetic features. No JEPA checkpoint participated. |
| [Visible gestures](../proof16/receipts.json) | 168 Godot window checks, 101 headless checks and 278 Unity Mono checks. A headless receipt cannot establish that an animation was visible. |
| [Offline player](../proof16/player.json) | 116 checks across windowed and headless runs with and without the worker. One real Qwen 0.5B request took 421 ms in a window. Speech can begin immediately while late gestures give way to the base animation. |
| [Gesture ranking](../proof16/gestures.json) | On 12 story beats, the first ordering matched 6 and the reversed ordering matched 8. 5 decisions changed. There were 0 and 0 unwanted gestures respectively. |

## Does the character raise a finger on every line?

In the Preview 14 [curator comparison](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/gesture/README.md), the game offered at most one permitted gesture at a time. The character stayed still on all six beats without traits. After changing the starting traits, the character raised a finger twice, touched a cuff once and stayed still three times. A save was restored after line four and the seventh line was interrupted in both runs. All three hosts used the same 0.5B model and agreed. This scenario simulated visibility receipts. The windowed sample above is counted separately.

## Can another model help with a reference?

The Preview 14 [reference review](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/advice/README.md) used a separate local Qwen2.5 0.5B run. Each host sent seven requests. The broker declined three early, the next three took 471–658 ms each, and the last was cancelled without writing to the world. Review is off by default and did not participate in the 704 scored inputs.

## Does restarting change latency on the same 32 inputs?

We kept the [first capture](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/launch16/first.json), taken while other verification processes ran. After the initial builds, a new process made [one more pass](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/launch16/later.json) over the [same inputs](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/launch16/inputs.json). Both were cold launches. Every host got 32/32 correct on both runs. Actions, targets, reasons and confirmation states matched row by row. P95 is the 31st sorted time in a batch of this size.

| P95, ms | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| First launch | 2.4651 | 1.6610 | 1.6674 |
| Later launch | 2.2256 | 0.8160 | 1.2839 |

Neither launch met the 1 ms goal on all three hosts. Machine load was uncontrolled, so the difference cannot be attributed to concurrent compilation alone. Run `python -I -B -S next/launch16/compare.py` to [check the arithmetic](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/launch16/compare.py). These are supplementary development runs, separate from the unfamiliar-scene score.

## How were answers kept out of tuning?

1. Freeze both readers, the weights, the [file digests](../transfer/3mn/freeze.json) and acceptance criteria first. Two authors independently designed four unfamiliar scenes apiece with six objects and four verbs per scene. Each contributed 256 openings and 96 follow-ups in English and Chinese. One set used invented settings and one used everyday physical settings.
2. Two separate reviewers saw only the scene catalogs and masked inputs. Both authors and reviewers were independent contexts of the same AI family. We screened lines and preceding turns against 72,810 normalized text digests and checked scene IDs. This cannot exclude all paraphrases.
3. Commit [the prompts and 20 file hashes](../transfer/3mn/commitments.json), execute the [registered procedure](../transfer/3mn/procedure.json), commit [42 first captures and six seals](../transfer/3mn/predictions), then open the labels. Original author intent remains the primary key. Preserve all disagreements. No fitting or outside service ran during capture.
4. Give the character a speaker, verbs, names and perceived candidates. For a follow-up, first create a pending preview from the preceding request. Then enter the correction, withdrawal or aside. Score only an exact route, verb and object. The right operation on the wrong object earns no credit.
5. Count each prompt once across three hosts. Simulate 16 event schedules per prompt, including denial, replacement, interruption before writing, timeout and lost acknowledgement. Remove each visible object in turn to test for silent substitution. Replays test consistency and authority and add no new prompts to the denominator.
6. Each set on each host needs at least 244/256 exact openings, 137/144 requested opening pairs and 92/96 follow-ups. Opening P95 must be at most 1 ms. Require all withdrawals and zero unsolicited proposals, wrong targets, unauthorized writes or duplicates. The warm comparison cannot rescue the original timing. The build badge reports automated checks only.

**One control changed before the new scenes arrived.** A preflight on known inputs found four differences in the unindexed .NET and Unity paths. An early return had dropped the normalized sentence. The correction touched one control file. The indexed candidate, exclusion list and acceptance criteria stayed fixed. See the [first manifest](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/control16/original.json), [failed comparison](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/control16/failed.json) and [correction](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/control16/uncached.py). The measurement check below verifies the scope of the change.

## Can an old action survive a timeout?

The [fault injection probe](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/deadline/Probe.cs) obtains a valid preview, then forces a timeout at one of four matching stages. Its 128 cases combine reserved and unreserved previews with interruptions and ambiguous replies. The previous token must expire, the new reply must be inert and the next sentence must not inherit the verb. Recovery must permit exactly one valid write. The probe checks behavior after a timeout. It cannot estimate how frequently a timeout occurs.

## What if only part of the world is visible?

The [partial observation study](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/sensing/observed.json) held back 48 simulated scenes with 1,536 transitions. Four predictors saw the same partial signals and could wait or ask for more information. A small JEPA-inspired predictor localized 249 of 252 visible events and raised 19 false alarms in 1,105 normal transitions. A simple paired baseline also located 249 events with only 14 false alarms. These results support keeping the learned approach experimental. The trial used no pretrained Meta weights and controlled no physical actuators.

## Recount from the checkout

Run at the repository root with Python 3.11 or newer. The first three commands verify recorded data, timings and charts. The last two need the .NET 10 SDK and rebuild into a fresh folder to compare decisions directly. Replays never replace the first measurements.

```sh
python -X utf8 -I -B -S next/verify.py
python -X utf8 -I -B -S next/charts.py --check
python -X utf8 -I -B -S next/check_measurements.py
python -X utf8 -I -B -S next/build.py --out .artifacts/verify16
python -X utf8 -I -B -S next/verify.py --kit .artifacts/verify16/DevKit
```

On your own project, hold out entire rooms or characters before training and calibration. Keep those rooms out of model selection, prompt changes and threshold tuning. Use [your own catalog](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/Developer/ROLES.md) to test the boundaries, then try players who have never seen a command template. Keep their first attempts, mid-sentence corrections, last-moment withdrawals and disappearing targets. Publish denominators, bad suggestions and actual writes per category.

## Scope

This Windows x64 machine ran .NET 10, Godot 4.8 and Unity 2022.3's bundled Mono. We did not run phone hardware, consoles, Unity Editor Play Mode or a physical robot. The game examples illustrate the contract. Outside simulation, physical limits, independent stop controls and manual takeover remain the host's responsibility.

[Source inventory](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/files.json) · [Reader digests](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/reader/runtime.json) · [Distribution differences](https://github.com/ehu66666y/gamecue-ai/blob/81239856fdecec20f7d39b5044d94590cebc02cb/next/distribution.json). The public kit has separately edited documentation and corresponding manifests. All 140 frozen runtime files match the scored build byte for byte.
