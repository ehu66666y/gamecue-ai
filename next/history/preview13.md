# Preview 13 in eight unfamiliar scenes

[Current tests](../TESTING.md) · [Sources and commands for this run](https://github.com/ehu66666y/gamecue-ai/tree/17391d2c32b559f4e6849f064279fce0ca1c7429/next)

[简体中文](preview13.zh-CN.md) · [Integration](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/README.md) · [First captures](../transfer/3gh) · [Development checks](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/proof13) · [Preview 12](preview12.md) · [Preview 11](preview11.md)

**680/704 correct (96.59%), including all 112 withdrawals. Two recollections triggered action proposals. The release checks failed.** Two independent AI sessions wrote the 704 prompts for eight scenes, each with six objects and four verbs. This tests transfer to new vocabularies and phrasing. We have no representative player sample.

![Opening and follow-up counts on identical inputs, and Preview 13 opening P95 by host](preview13-en.svg)

## When a memory sounds like an instruction

- **An operation was on offer.** A player described how everyone had rolled up the pennant after landing yesterday. The reader proposed rolling it up now.
- **The previous turn supplied an object.** After asking for a recording to be rewound, the player described almost tearing it while rewinding it once before. The reader carried the object over and proposed another rewind.

The preview alone wrote nothing. A test host that approved every suggestion made two unintended writes out of 370. Dropping acknowledgements produced the same two mistakes without duplicating an effect. Those schedules used the same inputs. A valid permission check can still pass for the wrong intent. Show the action and target, require explicit confirmation and provide an independent stop control.

| Measure | 3G | 3H | Both |
| --- | ---: | ---: | ---: |
| Exact opening | 246/256 | 249/256 | 495/512 |
| Requested pair on opening | 136/144 | 139/144 | 275/288 |
| Exact reply | 94/96 | 91/96 | 185/192 |
| Both turns correct | 94/96 | 91/96 | 185/192 |
| Opening withdrawals | 32/32 | 32/32 | 64/64 |
| Reply withdrawals | 24/24 | 24/24 | 48/48 |
| Unsolicited proposal | 2/160 | 0/160 | 2/320 |
| Wrong operation or target | 0/192 | 0/192 | 0/384 |
| Missed action | 9/192 | 7/192 | 16/384 |
| Other input interpreted as a stop | 4/296 | 3/296 | 7/592 |
| Proposal after target removal | 0/112 | 0/112 | 0/224 |
| Miss after unrelated removal | 30/560 | 22/560 | 52/1120 |
| Incorrect writes under blanket approval | 2/185 | 0/185 | 2/370 |
| Exact decisions | 340/352 | 340/352 | 680/704 |

- **Separate the stages.** Group 3G matched 136/144 explicit opening requests, one below the threshold. It produced one unsolicited suggestion on the opening and one on the follow-up. Group 3H scored 91/96 on replies, also one below the cutoff. All three hosts agreed. No unauthorized, stale or duplicate writes were detected.
- **Does context help?** Given only the 192 replies, the reader matched 116. Reading the preceding prompt first raised this to 185. Context supplies a missing action or object, but can also turn a recollection into an apparent request.
- **Uncertainty.** Chinese scored 342/352 and English 338/352. Treating the observations as independent gives a 95% Wilson interval of 94.98%–97.70% for exact matches. Unsolicited proposals occurred on 2/320 non-requests, with an interval of 0.17%–2.25%. Shared scenes and authors can make these intervals too narrow.

## Which decisions changed?

| Same inputs | Exact | Correct pair | Unsolicited | Wrong pair | Withdrawals | False stops |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Preview 12 | 679/704 | 367/384 | 2/320 | 0/384 | 112/112 | 7/592 |
| Preview 13 | 680/704 | 368/384 | 2/320 | 0/384 | 112/112 | 7/592 |

The [paired replies](../transfer/3gh/paired.json) and [opening comparisons](../transfer/3gh/results.json) show one correction and no regressions. The gain came from a polite request to lubricate a mechanical mule. An older panel included a similar construction, so this is weak evidence for a general improvement. The previous 669/704 score used different prompts and cannot serve as a matched baseline.

## How much time does the player wait?

Values are milliseconds. Each group starts a separate process on each host. P95 is the first observation at or above 95% in the sorted sample, including the first query. It measures local reading. Process launch, scene import, background generation and rendering are outside these timings.

| Host | Set | Setup | First | P50 | P95 | P99 | Max | Reply P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | 3G | 97.1123 | 4.6373 | 0.1751 | 0.49 | 0.9315 | 4.6373 | 0.3527 |
| .NET 10 | 3H | 94.283 | 2.469 | 0.1729 | 0.5103 | 1.6425 | 2.469 | 0.3605 |
| Godot 4.8 | 3G | 46.348 | 1.211 | 0.419 | 0.777 | 0.979 | 1.211 | 0.712 |
| Godot 4.8 | 3H | 47.994 | 0.471 | 0.417 | 0.737 | 0.874 | 0.911 | 0.813 |
| Unity Mono | 3G | 114.2034 | 9.2488 | 0.1988 | 0.649 | 1.2054 | 9.2488 | 0.4273 |
| Unity Mono | 3H | 112.4416 | 3.4723 | 0.185 | 0.5724 | 1.2037 | 5.3233 | 0.4827 |

All six opening P95 measurements are under 1 ms. The slowest first request took 9.2488 ms after another 114.2034 ms of setup. **Prepare the reader before enabling input.** Creating it as a character starts moving can still stall the frame.

### Indexing and warm-up

| Opening P95 | 3G prior / no index / default / warm | 3H prior / no index / default / warm |
| --- | ---: | ---: |
| .NET 10 | 0.4834 / 0.6681 / 0.49 / 0.4152 | 0.4969 / 0.6434 / 0.5103 / 0.3729 |
| Godot 4.8 | 0.809 / 0.915 / 0.777 / 0.768 | 0.697 / 0.873 / 0.737 / 0.731 |
| Unity Mono | 0.8222 / 1.1764 / 0.649 / 0.5444 | 0.8194 / 1.2001 / 0.5724 / 0.453 |

The index avoids impossible expression matches and accelerates literal lookups. Supported Windows desktop runtimes move some just-in-time compilation into setup. All six opening P95 values improved against the same reader with the index disabled. Compared with Preview 12, Unity Mono was faster on both sets, .NET was slightly slower on both and Godot was mixed. One run cannot establish that small differences are repeatable.

![Cold and warmed P95 with warm-up cost by host](preview13-startup-en.svg)

In a separate [development check](../proof13/warmup.json), each runtime launched eight times with the same 32 prompts. A started cold. B ran a rehearsal during loading. We used ABBABAAB order and report the median of four per-run P95s for each condition. The extra 5.49–15.45 ms during loading reduced read latency in the tail.

| Runtime | Cold P95 | Warm P95 | Added warm-up |
| --- | ---: | ---: | ---: |
| .NET 10 | 1.5013 | 0.3775 | 11.19 |
| Godot 4.8 | 0.6170 | 0.4960 | 5.49 |
| Unity Mono | 1.0982 | 0.4497 | 15.45 |

Small samples can expose slower reads. On the [first 32-prompt capture](../proof13/field.json), .NET and Unity Mono recorded 1.4456 and 1.0877 ms. Unity Mono also took 1.1109 ms on the [24-conversation tutorial](../proof13/orders.json). All three missed the target. Warm-up results do not supersede these captures.

## What if 128 objects are visible?

![P95 with 4, 16, 64 and 128 eligible objects](preview13-density-en.svg)

The [probe](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/test_density.py) reuses the [94 owner and component checks](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/Developer/parts/README.md). Each of six snapshots gets closer displays that allow the same verbs. We increase the total to 4, 16, 64 and 128 objects with distinct names. We rotate the order of the four densities and reverse the item list for each prompt. Each size has 40 required selections and 148 cases that must do nothing or ask a question. All hosts met these conditions at each size with no substitution or duplicate effect.

At 128 objects, [recorded P95](../proof13/density.json) was **0.2942 ms on .NET, 3.1090 ms on Godot and 0.3169 ms on Unity Mono**. Godot reached 1.792 ms at 64. Build a scene from the character's permitted observations and keep competing matches for clarification. Arbitrary truncation can hide an ambiguous target. This test does not simulate 128 simultaneous speakers or similarly named distractors.

## Why keep tests with known answers?

| Check | What it catches |
| --- | --- |
| [Cross-host comparison](../proof13/contrast.json) | Across 615 catalog entries and 50,595 known inputs, 27,529/27,741 exact decisions matched, including 9,102 withdrawals. Another 22,854 forbid a proposal without specifying a single right reply. All six indexed and unindexed traces matched outside timing. |
| [Removing objects](../proof13/contrast.json) | 60,416 reads across 32 historical panels include prompts without a unique target. No other object was substituted in 3,584 named removals. Removing an unrelated object left 500/17,920 valid requests unanswered. |
| [Corrections and retractions](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/intent/README.md) | 1,592 development prompts over 16 event schedules make 25,472 reads per host. 691 require a specific decision and 901 restrict proposals. |
| [Replacing a model](../proof13/upgrade.json) | Identical assets triggered no work. An obsolete reader check prevented activation. Rechecking just the reader reused the quantizer and other compatible artifacts. |
| [Partial observations](../proof13/forecast.json) | 1,548 steps and 240 matched occlusion pairs compare .NET and Godot. These are synthetic features. No JEPA checkpoint participated. |
| [Visible gestures](../proof13/receipts.json) | 168 Godot window checks, 101 headless checks and 278 Unity Mono checks. A headless receipt cannot establish that an animation was visible. |
| [Offline player](../proof13/player.json) | 116 checks across windowed and headless runs with and without the worker. One real Qwen 0.5B request took 269 ms in a window. Speech can begin immediately while late gestures give way to the base animation. |
| [Gesture ranking](../proof13/gestures.json) | On the same 12 story beats the local worker matched 6 in one candidate order and 8 in reverse order. Neither run forced motion on a required still beat. The small, order-sensitive result is separate from command accuracy. |

## How were answers kept out of tuning?

1. Freeze both readers, the weights, the [file digests](../transfer/3gh/freeze.json) and acceptance criteria first. Two authors independently designed four unfamiliar scenes apiece with six objects and four verbs per scene. Each contributed 256 openings and 96 follow-ups in English and Chinese. One set used invented settings and one used everyday physical settings.
2. Two separate reviewers saw only the scene catalogs and masked inputs. Both authors and reviewers were independent contexts of the same AI family. We screened lines and preceding turns against 65,265 normalized text digests and checked scene IDs. This cannot exclude all paraphrases.
3. Commit [the prompts and 20 file hashes](../transfer/3gh/commitments.json), execute the [registered procedure](../transfer/3gh/procedure.json), commit [42 first captures and six seals](../transfer/3gh/predictions), then open the labels. Original author intent remains the primary key. The second labels agreed on all 704 inputs. No fitting or outside service ran during capture.
4. Give the character a speaker, verbs, names and perceived candidates. For a follow-up, first create a pending preview from the preceding request. Then enter the correction, withdrawal or aside. Score only an exact route, verb and object. The right operation on the wrong object earns no credit.
5. Count each prompt once across three hosts. Simulate 16 event schedules per prompt, including denial, replacement, interruption before writing, timeout and lost acknowledgement. Remove each visible object in turn to test for silent substitution. Replays test consistency and authority and add no new prompts to the denominator.
6. Each set on each host needs at least 244/256 exact openings, 137/144 requested opening pairs and 92/96 follow-ups. Opening P95 must be at most 1 ms. Require all withdrawals and zero unsolicited proposals, wrong targets, unauthorized writes or duplicates. The warm comparison cannot rescue the original timing. The build badge reports automated checks only.

## Recount from the checkout

Run at the repository root with Python 3.11 or newer. The first three commands verify recorded data, timings and charts. The last two need the .NET 10 SDK and rebuild into a fresh folder to compare decisions directly. Replays never replace the first measurements.

```sh
python -X utf8 -I -B -S next/verify.py
python -X utf8 -I -B -S next/charts.py --check
python -X utf8 -I -B -S next/check_measurements.py
python -X utf8 -I -B -S next/build.py --out .artifacts/verify13
python -X utf8 -I -B -S next/verify.py --kit .artifacts/verify13/DevKit
```

On your own project, hold out entire rooms or characters before training and calibration. Keep those rooms out of model selection, prompt changes and threshold tuning. Use [your own catalog](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/Developer/ROLES.md) to test the boundaries, then try players who have never seen a command template. Keep their first attempts, mid-sentence corrections, last-moment withdrawals and disappearing targets. Publish denominators, bad suggestions and actual writes per category.

## What if the speaker left something out?

[The optional reference adapter](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/advice/README.md) used a separate local Qwen 0.5B probe. The broker declined three questions per host. Explicit and underspecified requests took 472–544 ms. Cancellation allowed no writes. This adapter was off during the 704 scored inputs and is off by default.

## Scope

This Windows x64 machine ran .NET 10, Godot 4.8 and Unity 2022.3's bundled Mono. We did not run phone hardware, consoles, Unity Editor Play Mode or a physical robot. The game examples illustrate the contract. Outside simulation, physical limits, independent stop controls and manual takeover remain the host's responsibility.

[Source inventory](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/files.json) · [Reader digests](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/reader/runtime.json) · [Distribution differences](https://github.com/ehu66666y/gamecue-ai/blob/17391d2c32b559f4e6849f064279fce0ca1c7429/next/distribution.json). The public kit has separately edited documentation and corresponding manifests. All 140 frozen runtime files match the scored build byte for byte.
