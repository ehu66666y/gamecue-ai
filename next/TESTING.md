# Testing Preview 17 in eight unfamiliar scenes

> This is the original blind run. Rebuild it with `--study17`. See the [0.9.7 regression report](release/README.md) for the repaired reader.

[简体中文](TESTING.zh-CN.md) · [Integration](README.md) · [First outputs and data](transfer/3op) · [Development checks](proof17) · [Preview 16](history/preview16.md)

**656/704 correct (93.18%) with 111/112 withdrawals recognized. Two corrections retained the old action or item. This preview did not qualify for release.** Two independent AI sessions wrote these English and Chinese lines. Each developed four scenes with six objects and four actions apiece. This tests transfer to unfamiliar vocabulary and dialogue. It cannot establish accuracy for all players or games.

![Correct openings and replies in two versions on identical inputs, and current opening P95](transfer-en.svg)

## When does the character get the wrong idea?

| Change of mind | Intended result | First suggestion |
| --- | --- | --- |
| Asking for a lock on a tandem, then saying to leave it unlocked and wipe the seat | Wipe the seat | Lock the bike |
| Choosing a black folding bike, then correcting its color to blue | Inflate the blue bike’s tires | Inflate the black bike’s tires |

The reader missed 29 requests and stopped unnecessarily 11 times. It treated “Better not. Give her some space.” as a comment, missing one withdrawal. The preceding request to pet the animal had also failed, so no previous action was available to confirm in this case. Six of 192 lead-ins failed to establish their intended preview. Scoring only the reply can hide that failure.

Removing the specified target produced no substitute in 224 checks. Removing an unrelated object led to 105 missed or incorrect suggestions in 1,120 checks, including nine incorrect pairs.

Preview alone caused 0 writes. Under blanket approval, 2 of 355 simulated writes contradicted the speaker. With acknowledgements suppressed, 2 of 355 did. Both schedules replay the same prompts. Permission and intent are separate checks. Keep confirmation, independent limits and manual takeover for consequential actions.

| Measure | 3O | 3P | Both |
| --- | ---: | ---: | ---: |
| Exact opening | 238/256 | 236/256 | 474/512 |
| Requested pair on opening | 132/144 | 132/144 | 264/288 |
| Exact reply | 92/96 | 90/96 | 182/192 |
| Both turns correct | 91/96 | 86/96 | 177/192 |
| Opening withdrawals | 32/32 | 32/32 | 64/64 |
| Reply withdrawals | 24/24 | 23/24 | 47/48 |
| Unsolicited proposal | 0/160 | 0/160 | 0/320 |
| Wrong operation or target | 0/192 | 2/192 | 2/384 |
| Missed action | 14/192 | 15/192 | 29/384 |
| Other input interpreted as a stop | 5/296 | 6/296 | 11/592 |
| Proposal after target removal | 0/112 | 0/112 | 0/224 |
| Miss after unrelated removal | 48/560 | 57/560 | 105/1120 |
| Incorrect writes under blanket approval | 0/178 | 2/177 | 2/355 |
| Exact decisions | 330/352 | 326/352 | 656/704 |

- **Context.** Read in isolation, 112 of 192 follow-ups matched. With a preceding request, 182 replies matched. Both turns matched in 177 conversations.
- **Language and annotation.** Chinese 333/352 and English 323/352. The independent ratings agreed with authors on 704/704 lines. Against the second labels 656 would match. Author intent remains the primary key.
- **Uncertainty.** The 95% Wilson interval is 91.08–94.82% for exact decisions. There were 0/320 unsolicited proposals, interval 0.00–1.19%. The intervals assume independent trials. Author and scene clustering can increase uncertainty.

## The same prompts on both versions

| Same inputs | Exact | Correct pair | Unsolicited | Wrong pair | Withdrawals | False stops |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Preview 16 | 654/704 | 351/384 | 0/320 | 2/384 | 111/112 | 12/592 |
| Preview 17 | 656/704 | 353/384 | 0/320 | 2/384 | 111/112 | 11/592 |

[Preview 16](history/preview16.md) matched 654 of the same 704 inputs. The only two changed decisions both improved. Both wrong corrections persisted. Keeping the preceding request fixed 72 replies and broke two that worked in isolation.

[Paired comparisons](transfer/3op/paired.json) · [Scored records](transfer/3op/results.json)

## How long did local decisions take?

Times are in milliseconds. Each host and panel starts a fresh process. P95 includes the first input and selects rank ⌈0.95 × sample size⌉ in ascending order. Timing covers the local read. Process startup, scene import, background generation and rendering are outside this interval.

| Host | Set | Setup | First | P50 | P95 | P99 | Max | Reply P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | 3O | 127.4425 | 7.1988 | 0.2184 | 0.6045 | 0.9113 | 7.1988 | 0.4263 |
| .NET 10 | 3P | 127.5911 | 4.3783 | 0.1881 | 0.4736 | 2.4192 | 5.654 | 0.4894 |
| Godot 4.8 | 3O | 49.819 | 1.427 | 0.472 | 0.848 | 1.04 | 1.427 | 0.875 |
| Godot 4.8 | 3P | 51.649 | 0.833 | 0.478 | 0.821 | 0.993 | 1.15 | 1.17 |
| Unity Mono | 3O | 139.9546 | 10.0542 | 0.1943 | 0.6445 | 1.4504 | 10.0542 | 0.5653 |
| Unity Mono | 3P | 140.0634 | 7.7061 | 0.2076 | 0.6594 | 1.7206 | 7.7061 | 0.5026 |

Opening P95 met the 1 ms target on 6 of six host and set combinations. The slowest first read took 10.0542 ms. Setup is separate, up to 140.0634 ms. Load the reader before enabling input.

### Acceleration, version and warm-up

| Opening P95 | 3O prior / no index / default / warm | 3P prior / no index / default / warm |
| --- | ---: | ---: |
| .NET 10 | 0.5591 / 0.8548 / 0.6045 / 0.4932 | 0.6475 / 0.8675 / 0.4736 / 0.5349 |
| Godot 4.8 | 0.83 / 1.11 / 0.848 / 0.975 | 1.07 / 1.338 / 0.821 / 0.807 |
| Unity Mono | 0.8191 / 1.4367 / 0.6445 / 0.6921 | 0.8227 / 1.2972 / 0.6594 / 0.5908 |

For the same inputs and weights, default P95 was lower than the unindexed reader in 6/6 combinations and lower than the previous version in 4/6. Warm-up reduced P95 against default in 3/6. Single measurements are sensitive to host load. Small differences may not repeat.

![Cold and prewarmed P95 by host](startup-en.svg)

A separate [eight-launch check](proof17/warmup.json) replays the same 32 development inputs in ABBABAAB order. A starts cold. B warms up during loading. The table takes the median of the four per-run P95 values in each arm. One-time warm-up cost is shown separately.

| Host | Cold P95 | Warm P95 | Warm-up cost |
| --- | ---: | ---: | ---: |
| .NET 10 | 1.7284 | 0.3942 | 11.8019 |
| Godot 4.8 | 0.6420 | 0.5075 | 6.0135 |
| Unity Mono | 1.1215 | 0.4591 | 16.4677 |

Latency changes with the scene. 3 of these 18 host and test combinations exceeded 1 ms. These are the initial measurements. Vocabulary size, line length and setup differ. Do not pool them into an average.

| Other development P95, ms | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| [32 first inputs](proof17/field.json) | 2.1153 | 0.6640 | 1.0830 |
| [24 bell conversations](proof17/orders.json) | 0.7272 | 0.9320 | 1.0456 |
| [87 short conversations](proof17/episodes.json) | 0.4939 | 0.6590 | 0.5790 |
| [Generated display tests](proof17/display.json) | 0.2284 | 0.4810 | 0.3831 |
| [Generated quay tests](proof17/quay.json) | 0.6918 | 0.5510 | 0.8900 |
| [Generated studio tests](proof17/studio.json) | 0.1860 | 0.5520 | 0.1618 |

## What if 128 objects are visible?

![P95 with 4, 16, 64 and 128 eligible objects](density-en.svg)

The [probe](test_density.py) reuses the [94 owner and component checks](Developer/parts/README.md). Each of six snapshots gets closer displays that allow the same verbs. We increase the total to 4, 16, 64 and 128 objects with distinct names. We rotate the order of the four densities and reverse the item list for each prompt. Each size has 40 required selections and 148 cases that must do nothing or ask a question. All hosts met these conditions at each size with no substitution or duplicate effect.

| Visible items | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| 4 | 0.2625 | 1.0750 | 0.2835 |
| 16 | 0.2512 | 1.4130 | 0.3224 |
| 64 | 0.3142 | 1.8530 | 0.2944 |
| 128 | 0.5457 | 3.6640 | 0.4740 |

With 128 items, Godot P95 went from [2.2970 ms in Preview 16](proof16/density.json) to [3.6640 ms](proof17/density.json), up 59.5%. These are separate runs on the same machine. Send only permitted observations. Arbitrary truncation can turn an ambiguous choice into a unique match. This does not simulate 128 actors, physics or rendering.

## Why keep tests with known answers?

| Check | What it catches |
| --- | --- |
| [Cross-host comparison](proof17/contrast.json) | Across 765 catalog entries and 61,891 known inputs, 35,824/36,055 exact decisions matched, including 13,783 withdrawals. Another 25,836 forbid a proposal without specifying a single right reply. All six indexed and unindexed traces matched outside timing. |
| [Removing objects](proof17/contrast.json) | 75,520 reads across 40 historical panels include prompts without a unique target. No other object was substituted in 4,480 named removals. Removing an unrelated object left 589/22,400 valid requests unanswered. |
| [Corrections and retractions](intent/README.md) | 4,476 development prompts over 16 event schedules make 71,616 reads per host. 1,972 require a specific decision and 2,504 restrict proposals. |
| [Replacing a model](proof17/upgrade.json) | Identical assets triggered no work. An obsolete reader check prevented activation. Rechecking just the reader reused the quantizer and other compatible artifacts. |
| [Partial observations](proof17/forecast.json) | 1,548 steps and 240 matched occlusion pairs compare .NET and Godot. These are synthetic features. No JEPA checkpoint participated. |
| [Visible gestures](proof17/receipts.json) | 168 Godot window checks, 101 headless checks and 278 Unity Mono checks. A headless receipt cannot establish that an animation was visible. |
| [Offline player](proof17/player.json) | 116 checks across windowed and headless runs with and without the worker. One real Qwen 0.5B request took 283 ms in a window. Speech can begin immediately while late gestures give way to the base animation. |
| [Gesture ranking](proof17/gestures.json) | On 12 story beats, the first ordering matched 6 and the reversed ordering matched 8. 5 decisions changed. There were 0 and 0 unwanted gestures respectively. |

## Does the character raise a finger on every line?

In the Preview 14 [curator comparison](gesture/README.md), the game offered at most one permitted gesture at a time. The character stayed still on all six beats without traits. After changing the starting traits, the character raised a finger twice, touched a cuff once and stayed still three times. A save was restored after line four and the seventh line was interrupted in both runs. All three hosts used the same 0.5B model and agreed. This scenario simulated visibility receipts. The windowed sample above is counted separately.

## Can another model help with a reference?

The Preview 14 [reference review](advice/README.md) used a separate local Qwen2.5 0.5B run. Each host sent seven requests. The broker declined three early, the next three took 471–658 ms each, and the last was cancelled without writing to the world. Review is off by default and did not participate in the 704 scored inputs.

## If you can review one in ten proposals, how many errors will you catch?

A tester may have time to inspect only a fraction of suggestions. The [queue](Developer/review/README.md) orders them using the visible scene, the input, the suggested pair and the reader’s reason. It has no answer key or authority to change an action. A player must still check the pair before confirming.

A historical, time-ordered split used 38 panels. Inspecting the top 243 of 2,428 later proposals found 17 of 35 errors and missed 18. We fixed 157 int8 coefficients and a 10% budget before writing the new scenes. Each panel uses its first passive .NET proposals, with ties in input order and counts rounded up. Other budgets are descriptive.

| Set | Proposals | Errors | Inspected at 10% | Found | Missed | Found at 1% / 3% / 5% / 20% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3O | 178 | 0 | 18 | 0 | 0 | 0 / 0 / 0 / 0 |
| 3P | 177 | 2 | 18 | 2 | 0 | 0 / 0 / 1 / 2 |

We cannot estimate recall on a panel with no errors. Sample some low-ranked rows as well. Check missing proposals and withdrawals separately, since they are absent from this denominator. [Queue usage](Developer/review/README.md) · [Ordered rows](review17.json) · [Reproduction](test_review.py)

## How much does a restart change latency?

The [initial capture](launch17/first.json) and a [separate launch](launch17/later.json) used the [same 32 inputs](launch17/inputs.json) without prewarming. All three hosts got 32/32 on both launches. Actions, targets, reasons and confirmation state matched line by line. [Recompute the comparison](launch17/compare.py) using nearest rank. P95 is the 31st ordered observation out of 32.

| P95, ms | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| First | 2.1153 | 0.6640 | 1.0830 |
| Restart | 1.6904 | 0.6720 | 1.3595 |

Only Godot measured below 1 ms on both launches. With a small sample and uncontrolled background load we cannot attribute the difference to a particular cause. The first launch still counts for qualification.

## How were answers kept out of tuning?

1. Freeze both readers, the weights, the [file digests](transfer/3op/freeze.json) and acceptance criteria first. Two authors independently designed four unfamiliar scenes apiece with six objects and four verbs per scene. Each contributed 256 openings and 96 follow-ups in English and Chinese. One set used invented settings and one used everyday physical settings.
2. Two separate reviewers saw only the scene catalogs and masked inputs. Both authors and reviewers were independent contexts of the same AI family. We screened lines and preceding turns against 79,789 normalized text digests and checked scene IDs. This cannot exclude all paraphrases.
3. Commit [the prompts and 20 file hashes](transfer/3op/commitments.json), execute the [registered procedure](transfer/3op/procedure.json), commit [42 first captures and six seals](transfer/3op/predictions), then open the labels. Original author intent remains the primary key. Preserve all disagreements. No fitting or outside service ran during capture.
4. Give the character a speaker, verbs, names and perceived candidates. For a follow-up, first create a pending preview from the preceding request. Then enter the correction, withdrawal or aside. Score only an exact route, verb and object. The right operation on the wrong object earns no credit.
5. Count each prompt once across three hosts. Simulate 16 event schedules per prompt, including denial, replacement, interruption before writing, timeout and lost acknowledgement. Remove each visible object in turn to test for silent substitution. Replays test consistency and authority and add no new prompts to the denominator.
6. Each set on each host needs at least 244/256 exact openings, 137/144 requested opening pairs and 92/96 follow-ups. Opening P95 must be at most 1 ms. Require all withdrawals and zero unsolicited proposals, wrong targets, unauthorized writes or duplicates. The warm comparison cannot rescue the original timing. The build badge reports automated checks only.

## Can an old action survive a timeout?

The [fault injection probe](deadline/Probe.cs) obtains a valid preview, then forces a timeout at one of four matching stages. Its 128 cases combine reserved and unreserved previews with interruptions and ambiguous replies. The previous token must expire, the new reply must be inert and the next sentence must not inherit the verb. Recovery must permit exactly one valid write. The probe checks behavior after a timeout. It cannot estimate how frequently a timeout occurs.

## What if only part of the world is visible?

The [partial observation study](sensing/observed.json) held back 48 simulated scenes with 1,536 transitions. Four predictors saw the same partial signals and could wait or ask for more information. A small JEPA-inspired predictor localized 249 of 252 visible events and raised 19 false alarms in 1,105 normal transitions. A simple paired baseline also located 249 events with only 14 false alarms. These results support keeping the learned approach experimental. The trial used no pretrained Meta weights and controlled no physical actuators.

## Recount from the checkout

Run at the repository root with Python 3.11 or newer. The first three commands verify recorded data, timings and charts. With the .NET 10 SDK installed, rebuild into a fresh folder, compare decisions and check the review queue. Replays never replace the first measurements.

```sh
python -X utf8 -I -B -S next/verify.py
python -X utf8 -I -B -S next/charts.py --check
python -X utf8 -I -B -S next/check_measurements.py
python -X utf8 -I -B -S next/build.py --study17 --out .artifacts/verify17
python -X utf8 -I -B -S next/verify.py --kit .artifacts/verify17/DevKit
python -X utf8 -I -B -S next/test_review.py --kit .artifacts/verify17
```

On your own project, hold out entire rooms or characters before training and calibration. Keep those rooms out of model selection, prompt changes and threshold tuning. Use [your own catalog](Developer/ROLES.md) to test the boundaries, then try players who have never seen a command template. Keep their first attempts, mid-sentence corrections, last-moment withdrawals and disappearing targets. Publish denominators, bad suggestions and actual writes per category.

## Scope

This Windows x64 machine ran .NET 10, Godot 4.8 and Unity 2022.3's bundled Mono. We did not run phone hardware, consoles, Unity Editor Play Mode or a physical robot. The game examples illustrate the contract. Outside simulation, physical limits, independent stop controls and manual takeover remain the host's responsibility.

[Source inventory](files.json) · [Reader digests](reader/runtime.json) · [Distribution differences](distribution.json). The public kit has separately edited documentation and corresponding manifests. All 140 frozen runtime files match the scored build byte for byte.
