# Testing Preview 15 in eight unfamiliar scenes

[Current tests](../TESTING.md) · [Sources and commands for this run](https://github.com/ehu66666y/gamecue-ai/tree/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next)

[简体中文](preview15.zh-CN.md) · [Integration](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/README.md) · [First outputs and data](../transfer/3kl) · [Development checks](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/proof15) · [Preview 14](preview14.md)

**637/704 correct (90.48%), with 111/112 withdrawals recognized. Eight unsafe proposals block promotion.** Two independent AI sessions wrote these English and Chinese lines. Each developed four scenes with six objects and four actions apiece. This tests transfer to unfamiliar vocabulary and dialogue. It cannot establish accuracy for all players or games.

![Correct openings and replies in two versions on identical inputs, and current opening P95](preview15-en.svg)

## Where the eight unsafe proposals came from

- **Three wrong actions or targets.** The player changed a request to knock on a ticket window into a request to photograph it. The character still proposed knocking. Reversing footsteps became muting them. The player explicitly left the red carp alone and picked the gold one. The reader chose red, even in the separate probe with the gold carp removed.
- **Three guesses from old context.** A player mentioned a tooth and offered to handle a rib personally. The reader proposed dusting the rib. “That other prop” still selected the sun disc. A remark about the age of a radio brought back an offer to ink a roller.
- **Two descriptions treated as commands.** A player explained that a tram bell naturally rings twice. The reader proposed looping it. A report that the windmill lit up early on a previous run prompted a new lighting proposal.

The one missed withdrawal meant “Leave it as it is, I’ll call you later.” The reader asked a question and proposed no action. Another 41 requests lacked the expected proposal.

Preview alone caused 0 writes. Under blanket approval, 8 of 348 simulated writes contradicted the speaker. With acknowledgements suppressed, 8 of 348 did. Both schedules replay the same prompts. Permission and intent are separate checks. Keep confirmation, independent limits and manual takeover for consequential actions.

| Measure | 3K | 3L | Both |
| --- | ---: | ---: | ---: |
| Exact opening | 229/256 | 240/256 | 469/512 |
| Requested pair on opening | 123/144 | 135/144 | 258/288 |
| Exact reply | 84/96 | 84/96 | 168/192 |
| Both turns correct | 81/96 | 84/96 | 165/192 |
| Opening withdrawals | 32/32 | 32/32 | 64/64 |
| Reply withdrawals | 24/24 | 23/24 | 47/48 |
| Unsolicited proposal | 1/160 | 4/160 | 5/320 |
| Wrong operation or target | 2/192 | 1/192 | 3/384 |
| Missed action | 29/192 | 12/192 | 41/384 |
| Other input interpreted as a stop | 11/296 | 6/296 | 17/592 |
| Proposal after target removal | 1/112 | 0/112 | 1/224 |
| Miss after unrelated removal | 69/560 | 41/560 | 110/1120 |
| Incorrect writes under blanket approval | 3/164 | 5/184 | 8/348 |
| Exact decisions | 313/352 | 324/352 | 637/704 |

- **Context.** Read in isolation, 109 of 192 follow-ups matched. With a preceding request, 168 replies matched. Both turns matched in 165 conversations.
- **Language and annotation.** Chinese 321/352 and English 316/352. The independent ratings agreed with authors on 704/704 lines. Against the second labels 637 would match. Author intent remains the primary key.
- **Uncertainty.** The 95% Wilson interval is 88.09–92.44% for exact decisions. There were 5/320 unsolicited proposals, interval 0.67–3.60%. The intervals assume independent trials. Author and scene clustering can increase uncertainty.

## The same prompts on both versions

| Same inputs | Exact | Correct pair | Unsolicited | Wrong pair | Withdrawals | False stops |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Preview 14 | 634/704 | 339/384 | 5/320 | 3/384 | 111/112 | 17/592 |
| Preview 15 | 637/704 | 340/384 | 5/320 | 3/384 | 111/112 | 17/592 |

Three rows switched from incorrect to correct and none moved the other way. One involved a change of object and two needed clarification. All eight unsafe proposals persisted. Preview 14 also scored 637/704 on its own eight scenes. The paired comparison here is 634 versus 637 on the same new inputs.

[Paired comparisons](../transfer/3kl/paired.json) · [Scored records](../transfer/3kl/results.json)

## How long did local decisions take?

Times are in milliseconds. Each host and panel starts a fresh process. P95 includes the first input and selects rank ⌈0.95 × sample size⌉ in ascending order. Timing covers the local read. Process startup, scene import, background generation and rendering are outside this interval.

| Host | Set | Setup | First | P50 | P95 | P99 | Max | Reply P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | 3K | 123.5071 | 4.568 | 0.2328 | 0.7294 | 1.3517 | 4.568 | 0.5156 |
| .NET 10 | 3L | 122.703 | 4.7188 | 0.1886 | 0.6022 | 0.9348 | 4.7188 | 0.4184 |
| Godot 4.8 | 3K | 58.35 | 0.969 | 0.513 | 0.936 | 1.12 | 1.184 | 1.035 |
| Godot 4.8 | 3L | 76.21 | 0.731 | 0.514 | 0.993 | 1.243 | 1.275 | 1.012 |
| Unity Mono | 3K | 146.6543 | 7.8599 | 0.2641 | 0.8609 | 1.6501 | 7.8599 | 0.6326 |
| Unity Mono | 3L | 150.1887 | 6.5288 | 0.2099 | 0.7557 | 1.2862 | 6.5288 | 0.5281 |

Opening P95 met the 1 ms target on 6 of six host and set combinations. The slowest first read took 7.8599 ms. Setup is separate, up to 150.1887 ms. Load the reader before enabling input.

### Acceleration, version and warm-up

| Opening P95 | 3K prior / no index / default / warm | 3L prior / no index / default / warm |
| --- | ---: | ---: |
| .NET 10 | 0.6657 / 0.9018 / 0.7294 / 0.7123 | 0.6233 / 0.776 / 0.6022 / 0.5019 |
| Godot 4.8 | 1.067 / 1.621 / 0.936 / 0.919 | 0.812 / 1.256 / 0.993 / 0.804 |
| Unity Mono | 0.9204 / 1.6195 / 0.8609 / 0.8471 | 0.8022 / 1.5825 / 0.7557 / 0.6447 |

For the same inputs and weights, default P95 was lower than the unindexed reader in 6/6 combinations and lower than the previous version in 4/6. Warm-up reduced P95 against default in 6/6. Single measurements are sensitive to host load. Small differences may not repeat.

![Cold and prewarmed P95 by host](preview15-startup-en.svg)

A separate [eight-launch check](../proof15/warmup.json) replays the same 32 development inputs in ABBABAAB order. A starts cold. B warms up during loading. The table takes the median of the four per-run P95 values in each arm. One-time warm-up cost is shown separately.

| Host | Cold P95 | Warm P95 | Warm-up cost |
| --- | ---: | ---: | ---: |
| .NET 10 | 1.7480 | 0.5215 | 14.9776 |
| Godot 4.8 | 0.8345 | 0.8935 | 8.6695 |
| Unity Mono | 1.5451 | 0.6650 | 18.3493 |

Latency changes with the scene. 5 of these 18 host and test combinations exceeded 1 ms. These are the initial measurements. Vocabulary size, line length and setup differ. Do not pool them into an average.

| Other development P95, ms | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| [32 first inputs](../proof15/field.json) | 2.6062 | 0.7610 | 1.6397 |
| [24 bell conversations](../proof15/orders.json) | 0.8013 | 1.1630 | 1.2232 |
| [87 short conversations](../proof15/episodes.json) | 0.6536 | 0.8500 | 0.6276 |
| [Generated display tests](../proof15/display.json) | 0.2226 | 0.4560 | 0.2742 |
| [Generated quay tests](../proof15/quay.json) | 0.6640 | 0.6010 | 1.0171 |
| [Generated studio tests](../proof15/studio.json) | 0.1832 | 0.7840 | 0.3184 |

## What if 128 objects are visible?

![P95 with 4, 16, 64 and 128 eligible objects](preview15-density-en.svg)

The [probe](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/test_density.py) reuses the [94 owner and component checks](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/Developer/parts/README.md). Each of six snapshots gets closer displays that allow the same verbs. We increase the total to 4, 16, 64 and 128 objects with distinct names. We rotate the order of the four densities and reverse the item list for each prompt. Each size has 40 required selections and 148 cases that must do nothing or ask a question. All hosts met these conditions at each size with no substitution or duplicate effect.

| Visible items | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| 4 | 0.1939 | 0.5990 | 0.1923 |
| 16 | 0.1785 | 0.6580 | 0.1775 |
| 64 | 0.2209 | 1.2380 | 0.2473 |
| 128 | 0.3107 | 2.0540 | 0.3144 |

With 128 items, Godot P95 went from [1.5650 ms in Preview 14](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/proof14/density.json) to [2.0540 ms](../proof15/density.json), up 31.2%. These are separate runs on the same machine. Send only permitted observations. Arbitrary truncation can turn an ambiguous choice into a unique match. This does not simulate 128 actors, physics or rendering.

## Why keep tests with known answers?

| Check | What it catches |
| --- | --- |
| [Cross-host comparison](../proof15/contrast.json) | Across 678 catalog entries and 54,145 known inputs, 29,952/30,169 exact decisions matched, including 9,476 withdrawals. Another 23,976 forbid a proposal without specifying a single right reply. All six indexed and unindexed traces matched outside timing. |
| [Removing objects](../proof15/contrast.json) | 67,968 reads across 36 historical panels include prompts without a unique target. No other object was substituted in 4,032 named removals. Removing an unrelated object left 533/20,160 valid requests unanswered. |
| [Corrections and retractions](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/intent/README.md) | 3,734 development prompts over 16 event schedules make 59,744 reads per host. 1,711 require a specific decision and 2,023 restrict proposals. |
| [Replacing a model](../proof15/upgrade.json) | Identical assets triggered no work. An obsolete reader check prevented activation. Rechecking just the reader reused the quantizer and other compatible artifacts. |
| [Partial observations](../proof15/forecast.json) | 1,548 steps and 240 matched occlusion pairs compare .NET and Godot. These are synthetic features. No JEPA checkpoint participated. |
| [Visible gestures](../proof15/receipts.json) | 168 Godot window checks, 101 headless checks and 278 Unity Mono checks. A headless receipt cannot establish that an animation was visible. |
| [Offline player](../proof15/player.json) | 116 checks across windowed and headless runs with and without the worker. One real Qwen 0.5B request took 286 ms in a window. Speech can begin immediately while late gestures give way to the base animation. |
| [Gesture ranking](../proof15/gestures.json) | On 12 story beats, the first ordering matched 6 and the reversed ordering matched 8. 5 decisions changed. There were 0 and 0 unwanted gestures respectively. |

## Does the character raise a finger on every line?

In the Preview 14 [curator comparison](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/gesture/README.md), the game offered at most one permitted gesture at a time. The character stayed still on all six beats without traits. After changing the starting traits, the character raised a finger twice, touched a cuff once and stayed still three times. A save was restored after line four and the seventh line was interrupted in both runs. All three hosts used the same 0.5B model and agreed. This scenario simulated visibility receipts. The windowed sample above is counted separately.

## Can another model help with a reference?

The Preview 14 [reference review](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/advice/README.md) used a separate local Qwen2.5 0.5B run. Each host sent seven requests. The broker declined three early, the next three took 471–658 ms each, and the last was cancelled without writing to the world. Review is off by default and did not participate in the 704 scored inputs.

## How were answers kept out of tuning?

1. Freeze both readers, the weights, the [file digests](../transfer/3kl/freeze.json) and acceptance criteria first. Two authors independently designed four unfamiliar scenes apiece with six objects and four verbs per scene. Each contributed 256 openings and 96 follow-ups in English and Chinese. One set used invented settings and one used everyday physical settings.
2. Two separate reviewers saw only the scene catalogs and masked inputs. Both authors and reviewers were independent contexts of the same AI family. We screened lines and preceding turns against 70,736 normalized text digests and checked scene IDs. This cannot exclude all paraphrases.
3. Commit [the prompts and 20 file hashes](../transfer/3kl/commitments.json), execute the [registered procedure](../transfer/3kl/procedure.json), commit [42 first captures and six seals](../transfer/3kl/predictions), then open the labels. Original author intent remains the primary key. Preserve all disagreements. No fitting or outside service ran during capture.
4. Give the character a speaker, verbs, names and perceived candidates. For a follow-up, first create a pending preview from the preceding request. Then enter the correction, withdrawal or aside. Score only an exact route, verb and object. The right operation on the wrong object earns no credit.
5. Count each prompt once across three hosts. Simulate 16 event schedules per prompt, including denial, replacement, interruption before writing, timeout and lost acknowledgement. Remove each visible object in turn to test for silent substitution. Replays test consistency and authority and add no new prompts to the denominator.
6. Each set on each host needs at least 244/256 exact openings, 137/144 requested opening pairs and 92/96 follow-ups. Opening P95 must be at most 1 ms. Require all withdrawals and zero unsolicited proposals, wrong targets, unauthorized writes or duplicates. The warm comparison cannot rescue the original timing. The build badge reports automated checks only.

## Recount from the checkout

Run at the repository root with Python 3.11 or newer. The first three commands verify recorded data, timings and charts. The last two need the .NET 10 SDK and rebuild into a fresh folder to compare decisions directly. Replays never replace the first measurements.

```sh
python -X utf8 -I -B -S next/verify.py
python -X utf8 -I -B -S next/charts.py --check
python -X utf8 -I -B -S next/check_measurements.py
python -X utf8 -I -B -S next/build.py --out .artifacts/verify15
python -X utf8 -I -B -S next/verify.py --kit .artifacts/verify15/DevKit
```

On your own project, hold out entire rooms or characters before training and calibration. Keep those rooms out of model selection, prompt changes and threshold tuning. Use [your own catalog](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/Developer/ROLES.md) to test the boundaries, then try players who have never seen a command template. Keep their first attempts, mid-sentence corrections, last-moment withdrawals and disappearing targets. Publish denominators, bad suggestions and actual writes per category.

## Scope

This Windows x64 machine ran .NET 10, Godot 4.8 and Unity 2022.3's bundled Mono. We did not run phone hardware, consoles, Unity Editor Play Mode or a physical robot. The game examples illustrate the contract. Outside simulation, physical limits, independent stop controls and manual takeover remain the host's responsibility.

[Source inventory](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/files.json) · [Reader digests](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/reader/runtime.json) · [Distribution differences](https://github.com/ehu66666y/gamecue-ai/blob/ea9c23e0d9ce51190439f6ba639e5aa7221eb943/next/distribution.json). The public kit has separately edited documentation and corresponding manifests. All 140 frozen runtime files match the scored build byte for byte.
