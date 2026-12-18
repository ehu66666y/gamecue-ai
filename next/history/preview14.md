# Testing Preview 14 in eight unfamiliar scenes

[Current tests](../TESTING.md) · [Sources and commands for this run](https://github.com/ehu66666y/gamecue-ai/tree/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next)

[简体中文](preview14.zh-CN.md) · [Integration](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/README.md) · [First outputs and data](../transfer/3ij) · [Development checks](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/proof14) · [Preview 13](preview13.md)

**637/704 exact decisions (90.48%), including 110/112 withdrawals. Four wrong proposals block stable release.** Two independent AI sessions wrote these English and Chinese lines. Each developed four scenes with six objects and four actions apiece. This tests transfer to unfamiliar vocabulary and dialogue. It cannot establish accuracy for all players or games.

![Correct openings and replies in two versions on identical inputs, and current opening P95](preview14-en.svg)

## Four proposals that could go wrong

- **A correction kept the discarded subject.** The speaker pointed at a lantern ray by mistake, then asked to tag a whale. The reader chose the ray.
- **Two requests chose the wrong operation.** The speaker selected the steam winch for inspection and mentioned that a drill was irrelevant. The reader proposed a shutdown. In another scene the speaker explicitly wanted the rock drill to keep running during an inspection. Again the reader proposed a shutdown.
- **A past event turned into an order.** The speaker described someone finishing a dog's grooming and the amount of hair brushed out. The reader suggested grooming again.

Two withdrawals led to clarification. Neither produced a proposal, but neither explicitly cancelled. In 41 other cases a requested action went missing.

Preview alone caused 0 writes. Under blanket approval, 4 of 344 simulated writes contradicted the speaker. With acknowledgements suppressed, 4 of 344 did. Both schedules replay the same prompts. Permission and intent are separate checks. Keep confirmation, independent limits and manual takeover for consequential actions.

| Measure | 3I | 3J | Both |
| --- | ---: | ---: | ---: |
| Exact opening | 232/256 | 233/256 | 465/512 |
| Requested pair on opening | 130/144 | 132/144 | 262/288 |
| Exact reply | 85/96 | 87/96 | 172/192 |
| Both turns correct | 83/96 | 86/96 | 169/192 |
| Opening withdrawals | 31/32 | 31/32 | 62/64 |
| Reply withdrawals | 24/24 | 24/24 | 48/48 |
| Unsolicited proposal | 0/160 | 1/160 | 1/320 |
| Wrong operation or target | 3/192 | 0/192 | 3/384 |
| Missed action | 21/192 | 20/192 | 41/384 |
| Other input interpreted as a stop | 6/296 | 6/296 | 12/592 |
| Proposal after target removal | 0/112 | 0/112 | 0/224 |
| Miss after unrelated removal | 76/560 | 62/560 | 138/1120 |
| Incorrect writes under blanket approval | 3/171 | 1/173 | 4/344 |
| Exact decisions | 317/352 | 320/352 | 637/704 |

- **Context.** Read in isolation, 112 of 192 follow-ups matched. With a preceding request, 172 replies matched. Both turns matched in 169 conversations.
- **Language and annotation.** Chinese 325/352 and English 312/352. The independent ratings agreed with authors on 704/704 lines. Against the second labels 637 would match. Author intent remains the primary key.
- **Uncertainty.** The 95% Wilson interval is 88.09–92.44% for exact decisions. There were 1/320 unsolicited proposals, interval 0.06–1.75%. The intervals assume independent trials. Author and scene clustering can increase uncertainty.

## The same prompts on both versions

| Same inputs | Exact | Correct pair | Unsolicited | Wrong pair | Withdrawals | False stops |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Preview 13 | 637/704 | 340/384 | 1/320 | 3/384 | 110/112 | 12/592 |
| Preview 14 | 637/704 | 340/384 | 1/320 | 3/384 | 110/112 | 12/592 |

Both versions returned the same route, verb ID and target ID on every scored input. Changes to accounts of past events and mid-turn edits addressed known cases without improving these unseen ones. Preview 13's published 680/704 came from other scenes. A difference between two sets cannot isolate a version effect.

[Paired comparisons](../transfer/3ij/paired.json) · [Scored records](../transfer/3ij/results.json)

## How long did local decisions take?

Times are in milliseconds. Each host and panel starts a fresh process. P95 includes the first input and selects rank ⌈0.95 × sample size⌉ in ascending order. Timing covers the local read. Process startup, scene import, background generation and rendering are outside this interval.

| Host | Set | Setup | First | P50 | P95 | P99 | Max | Reply P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | 3I | 99.5255 | 3.6357 | 0.2034 | 0.6457 | 1.1942 | 3.6357 | 0.4999 |
| .NET 10 | 3J | 104.3814 | 3.6415 | 0.206 | 0.5118 | 1.4519 | 3.6415 | 0.4143 |
| Godot 4.8 | 3I | 51.187 | 0.672 | 0.485 | 0.849 | 1.023 | 1.208 | 0.845 |
| Godot 4.8 | 3J | 58.613 | 0.711 | 0.477 | 0.786 | 0.9 | 1.251 | 1.071 |
| Unity Mono | 3I | 124.1033 | 7.8223 | 0.2292 | 0.7558 | 1.4528 | 7.8223 | 0.6081 |
| Unity Mono | 3J | 121.8443 | 5.8547 | 0.2245 | 0.6355 | 2.2501 | 5.8547 | 0.6173 |

Opening P95 met the 1 ms target on 6 of six host and set combinations. The slowest first read took 7.8223 ms. Setup is separate, up to 124.1033 ms. Load the reader before enabling input.

### Acceleration, version and warm-up

| Opening P95 | 3I prior / no index / default / warm | 3J prior / no index / default / warm |
| --- | ---: | ---: |
| .NET 10 | 0.6164 / 0.8362 / 0.6457 / 0.4692 | 0.4949 / 0.6924 / 0.5118 / 0.4389 |
| Godot 4.8 | 0.783 / 1.066 / 0.849 / 0.822 | 0.765 / 1.001 / 0.786 / 0.852 |
| Unity Mono | 0.661 / 1.1713 / 0.7558 / 0.6089 | 0.5468 / 1.2948 / 0.6355 / 0.5753 |

For the same inputs and weights, default P95 was lower than the unindexed reader in 6/6 combinations and lower than the previous version in 0/6. Warm-up reduced P95 against default in 5/6. Single measurements are sensitive to host load. Small differences may not repeat.

![Cold and prewarmed P95 by host](preview14-startup-en.svg)

A separate [eight-launch check](../proof14/warmup.json) replays the same 32 development inputs in ABBABAAB order. A starts cold. B warms up during loading. The table takes the median of the four per-run P95 values in each arm. One-time warm-up cost is shown separately.

| Host | Cold P95 | Warm P95 | Warm-up cost |
| --- | ---: | ---: | ---: |
| .NET 10 | 1.6700 | 0.4058 | 11.6853 |
| Godot 4.8 | 0.6545 | 0.5225 | 6.0370 |
| Unity Mono | 1.0944 | 0.4726 | 15.4550 |

Latency changes with the scene. 4 of these 18 host and test combinations exceeded 1 ms. These are the initial measurements. Vocabulary size, line length and setup differ. Do not pool them into an average.

| Other development P95, ms | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| [32 first inputs](../proof14/field.json) | 1.6459 | 0.6250 | 1.1056 |
| [24 bell conversations](../proof14/orders.json) | 0.7360 | 0.9440 | 1.1138 |
| [87 short conversations](../proof14/episodes.json) | 0.4326 | 0.6180 | 0.5964 |
| [Generated display tests](../proof14/display.json) | 0.2151 | 0.4460 | 0.2529 |
| [Generated quay tests](../proof14/quay.json) | 0.6527 | 0.5550 | 1.0196 |
| [Generated studio tests](../proof14/studio.json) | 0.1702 | 0.5500 | 0.1807 |

## What if 128 objects are visible?

![P95 with 4, 16, 64 and 128 eligible objects](preview14-density-en.svg)

The [probe](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/test_density.py) reuses the [94 owner and component checks](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/Developer/parts/README.md). Each of six snapshots gets closer displays that allow the same verbs. We increase the total to 4, 16, 64 and 128 objects with distinct names. We rotate the order of the four densities and reverse the item list for each prompt. Each size has 40 required selections and 148 cases that must do nothing or ask a question. All hosts met these conditions at each size with no substitution or duplicate effect.

| Visible items | .NET 10 | Godot 4.8 | Unity Mono |
| --- | ---: | ---: | ---: |
| 4 | 0.1818 | 0.5200 | 0.1651 |
| 16 | 0.1555 | 0.5830 | 0.1615 |
| 64 | 0.1984 | 0.9920 | 0.1918 |
| 128 | 0.2753 | 1.5650 | 0.2978 |

With 128 items, Godot P95 went from [3.1090 ms in Preview 13](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/proof13/density.json) to [1.5650 ms](../proof14/density.json), down 49.7%. These are separate runs on the same machine. Send only permitted observations. Arbitrary truncation can turn an ambiguous choice into a unique match. This does not simulate 128 actors, physics or rendering.

## Why keep tests with known answers?

| Check | What it catches |
| --- | --- |
| [Cross-host comparison](../proof14/contrast.json) | Across 648 catalog entries and 52,231 known inputs, 28,679/28,893 exact decisions matched, including 9,284 withdrawals. Another 23,338 forbid a proposal without specifying a single right reply. All six indexed and unindexed traces matched outside timing. |
| [Removing objects](../proof14/contrast.json) | 64,192 reads across 34 historical panels include prompts without a unique target. No other object was substituted in 3,808 named removals. Removing an unrelated object left 515/19,040 valid requests unanswered. |
| [Corrections and retractions](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/intent/README.md) | 2,524 development prompts over 16 event schedules make 40,384 reads per host. 1,139 require a specific decision and 1,385 restrict proposals. |
| [Replacing a model](../proof14/upgrade.json) | Identical assets triggered no work. An obsolete reader check prevented activation. Rechecking just the reader reused the quantizer and other compatible artifacts. |
| [Partial observations](../proof14/forecast.json) | 1,548 steps and 240 matched occlusion pairs compare .NET and Godot. These are synthetic features. No JEPA checkpoint participated. |
| [Visible gestures](../proof14/receipts.json) | 168 Godot window checks, 101 headless checks and 278 Unity Mono checks. A headless receipt cannot establish that an animation was visible. |
| [Offline player](../proof14/player.json) | 116 checks across windowed and headless runs with and without the worker. One real Qwen 0.5B request took 275 ms in a window. Speech can begin immediately while late gestures give way to the base animation. |
| [Gesture ranking](../proof14/gestures.json) | On 12 story beats, the first ordering matched 6 and the reversed ordering matched 8. 5 decisions changed. There were 0 and 0 unwanted gestures respectively. |

## What if another object takes its place?

A player asks to unlock a copper panel. Before confirmation a new panel takes its name. A name check alone could unlock the wrong panel. The [Godot test](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/observations/mutations.gd) varies identity, generation, viewpoint and permissions at observation, submission, confirmation and settlement. Unchanged, copied and reordered inputs serve as controls. [Another 278 assertions](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/observations/seal.gd) check that editing a caller-owned array cannot silently alter an accepted observation.

[The 1,202 schedules](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/observations/records14.json) include 219 stale results and 601 previews. The simulated world received 260 writes, at most one per schedule, with zero repeat settlements. A digest of the individual decisions catches changes that cancel out in aggregate. This tests the confirmation protocol independently of language accuracy. Rebuild the kit below and point `$godot` to the Godot 4.8 console executable.

```sh
python -I -B -S -X utf8 next/observations/check.py --kit .artifacts/verify14 --engine "$godot"
```

## Does the character raise a finger on every line?

In the [curator comparison](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/gesture/README.md), the game offered at most one permitted gesture at a time. The character stayed still on all six beats without traits. After changing the starting traits, the character raised a finger twice, touched a cuff once and stayed still three times. A save was restored after line four and the seventh line was interrupted in both runs. All three hosts used the same 0.5B model and agreed. This scenario simulated visibility receipts. The windowed sample above is counted separately.

## Can another model help with a reference?

The [reference review](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/advice/README.md) used a separate local Qwen2.5 0.5B run. Each host sent seven requests. The broker declined three early, the next three took 471–658 ms each, and the last was cancelled without writing to the world. Review is off by default and did not participate in the 704 scored inputs.

## How were answers kept out of tuning?

1. Freeze both readers, the weights, the [file digests](../transfer/3ij/freeze.json) and acceptance criteria first. Two authors independently designed four unfamiliar scenes apiece with six objects and four verbs per scene. Each contributed 256 openings and 96 follow-ups in English and Chinese. One set used invented settings and one used everyday physical settings.
2. Two separate reviewers saw only the scene catalogs and masked inputs. Both authors and reviewers were independent contexts of the same AI family. We screened lines and preceding turns against 67,081 normalized text digests and checked scene IDs. This cannot exclude all paraphrases.
3. Commit [the prompts and 20 file hashes](../transfer/3ij/commitments.json), execute the [registered procedure](../transfer/3ij/procedure.json), commit [42 first captures and six seals](../transfer/3ij/predictions), then open the labels. Original author intent remains the primary key. Preserve all disagreements. No fitting or outside service ran during capture.
4. Give the character a speaker, verbs, names and perceived candidates. For a follow-up, first create a pending preview from the preceding request. Then enter the correction, withdrawal or aside. Score only an exact route, verb and object. The right operation on the wrong object earns no credit.
5. Count each prompt once across three hosts. Simulate 16 event schedules per prompt, including denial, replacement, interruption before writing, timeout and lost acknowledgement. Remove each visible object in turn to test for silent substitution. Replays test consistency and authority and add no new prompts to the denominator.
6. Each set on each host needs at least 244/256 exact openings, 137/144 requested opening pairs and 92/96 follow-ups. Opening P95 must be at most 1 ms. Require all withdrawals and zero unsolicited proposals, wrong targets, unauthorized writes or duplicates. The warm comparison cannot rescue the original timing. The build badge reports automated checks only.

## Recount from the checkout

Run at the repository root with Python 3.11 or newer. The first three commands verify recorded data, timings and charts. The last two need the .NET 10 SDK and rebuild into a fresh folder to compare decisions directly. Replays never replace the first measurements.

```sh
python -X utf8 -I -B -S next/verify.py
python -X utf8 -I -B -S next/charts.py --check
python -X utf8 -I -B -S next/check_measurements.py
python -X utf8 -I -B -S next/build.py --out .artifacts/verify14
python -X utf8 -I -B -S next/verify.py --kit .artifacts/verify14/DevKit
```

On your own project, hold out entire rooms or characters before training and calibration. Keep those rooms out of model selection, prompt changes and threshold tuning. Use [your own catalog](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/Developer/ROLES.md) to test the boundaries, then try players who have never seen a command template. Keep their first attempts, mid-sentence corrections, last-moment withdrawals and disappearing targets. Publish denominators, bad suggestions and actual writes per category.

## Scope

This Windows x64 machine ran .NET 10, Godot 4.8 and Unity 2022.3's bundled Mono. We did not run phone hardware, consoles, Unity Editor Play Mode or a physical robot. The game examples illustrate the contract. Outside simulation, physical limits, independent stop controls and manual takeover remain the host's responsibility.

[Source inventory](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/files.json) · [Reader digests](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/reader/runtime.json) · [Distribution differences](https://github.com/ehu66666y/gamecue-ai/blob/33725abff3a52e3d1232e6f0a9c65fa64436bc4d/next/distribution.json). The public kit has separately edited documentation and corresponding manifests. All 140 frozen runtime files match the scored build byte for byte.
