# What happened in eight unfamiliar scenes

[简体中文](TESTING.zh-CN.md) · [Integration](README.md) · [Raw decisions](evidence) · [Local checks](measurements)

**Preview 9 matched 670 of 704 turns (95.17%). It missed the release criteria.** Imagine an animal keeper asking which animal to groom. The player comments on the way the moon fox's fur flattens in the rain. GameCue treated the animal's name as a selection. Show the proposed action and target to the player, allow interruptions and wait for confirmation.

![Preview 8 and Preview 9 made the same choices on the new inputs. The charts also show opening P95 by host.](transfer-en.svg)

## Why keep confirmation?

| Risk | First observation | Interpretation |
| --- | ---: | --- |
| Giving the right suggestion when requested | 362 / 384 | 22 requests missed. No proposed verb or target was swapped for another on those requests. |
| Proposing an action without a request | 2 / 320 | Both were descriptions. The denominator includes remarks, requests for clarification and withdrawals. |
| Recognizing a withdrawal | 111 / 112 | One English cancellation at the end of a sentence got a clarification. Ten other turns were stopped unnecessarily. |
| Approving every suggestion | 2 / 364 wrong writes | Simulated writes only. Retrying after a lost acknowledgment repeated the same two mistakes in a separate run. |
| Writing without permission or writing twice | 0 | Each host exercised 16 schedules including denial, expiry, a newer input, interruption at the write boundary and a lost acknowledgment. |
| Removing the requested item | 0 / 224 substitutions | After removing an unrelated item, 1,061 of 1,120 choices remained correct. The other 59 abstained. |

Use zero-based indices. [Q opening 127](evidence/Q/sealed/cases.json) mentions a fish left in a bowl. [R opening 207](evidence/R/sealed/cases.json) describes the fox. R opening 31 cancels a takeout order after a change of plans. The host's authority check can reject stale and unapproved commands. It cannot infer whether a player meant a suggestion that the game already approved.

## Measure the value of context

| Set | Opening | Reply alone | Reply with context | Both turns correct |
| --- | ---: | ---: | ---: | ---: |
| Q | 249 / 256 | 50 / 96 | 91 / 96 | 91 / 96 |
| R | 241 / 256 | 51 / 96 | 89 / 96 | 87 / 96 |
| Combined | 490 / 512 | 101 / 192 | 180 / 192 | 178 / 192 |

Each reply had its own preceding request. Keeping that context helped 80 turns and hurt one. Five of the nine missed action requests on replies also lacked a correct preceding proposal. A pronoun needs a valid referent. This paired comparison measures the effect of the two complete processing paths.

Preview 9 checks speaker attribution, quotations, explicit changes of mind and the order of items in speech. Godot caches normalized vocabulary and skips impossible matches. C# prepares fixed expressions at setup and shares a scan within each utterance. Passing the filter still requires the original match. On the same new inputs, [Preview 8, Preview 8 with the performance changes alone, and Preview 9](evidence/paired.json) each matched 670 turns. Both releases gave the same routes, verbs and targets. Opening P95 fell in five of six comparisons. In R, Godot went from 0.857 to 0.894 ms.

## Where the time went

Windows x64, .NET SDK 10.0.303, headless Godot 4.8 and Mono 6.13 from Unity 2022.3. All values are milliseconds. P95 uses rank 244 of 256 openings or 92 of 96 replies within each set. The opening series includes the first query without a warm-up.

| Host and set | P8 opening P95 | P9 opening P95 | Reply P95 | First read | Setup |
| --- | ---: | ---: | ---: | ---: | ---: |
| .NET Q | 0.661 | 0.543 | 0.402 | 4.938 | 185.630 |
| .NET R | 0.603 | 0.555 | 0.412 | 6.049 | 187.166 |
| Godot Q | 1.063 | 0.828 | 0.907 | 1.232 | 41.303 |
| Godot R | 0.857 | 0.894 | 0.900 | 1.132 | 39.896 |
| Unity Mono Q | 0.918 | 0.772 | 0.498 | 45.932 | 106.821 |
| Unity Mono R | 0.865 | 0.784 | 0.583 | 45.533 | 104.871 |

This times local instruction parsing. Setup, speech recognition, rendering, navigation and story inference are separate. A single capture per host and set cannot establish small speed differences. Prepare the reader during loading and measure cold starts and tail latency against your own frame budget.

## Keeping development and evaluation separate

1. [Freeze the runtime, tooling and exposure index digests](evidence/freeze.json). Two isolated AI sessions then wrote four fictional settings each. Each setting has six objects, four actions, 64 openings and 24 replies, evenly split between English and Chinese. [File commitments](evidence/commitments.json) cover the inputs, labels and reviews. Normalized-text checks cannot exclude similar themes. Animal care, baking and audio recur across sets.
2. Two other AI sessions of the same model family rated the public inputs without seeing the answers. They agreed with the authors on 704 decisions. These synthetic conversations contain no player logs. Shared biases are possible. The published hashes enable consistency checks. They cannot independently establish authorship conditions or semantic novelty.
3. Feed masked inputs to three hosts following the [fixed procedure](evidence/procedure.json). Commit 42 traces with six seals before revealing the keys. Score the exact route, verb and target. Only the initial passive schedule counts for replies. Schedules, hosts and replays do not increase the sample size. Retain the original scores and all misses after debugging.
4. Each host must independently reach 244/256 openings, 137/144 requested pairs, 32/32 withdrawals, no substitution for a missing target and P95 at or below 1 ms in each set. Replies require 92/96 correct and 24/24 withdrawals. Both stages require zero unsolicited and misdirected suggestions, with authority checks and host parity. Q missed one reply beyond the limit and had one false suggestion. R also missed a withdrawal and fell short on openings, requested pairs and replies.
5. Treating turns as independent gives a descriptive 95% Wilson interval of 93.33%–96.52% for exact matches and 0.17%–2.25% for false suggestions. Lines within a scene are related. Validate again on original game data and the intended device.

## Separate developer checks

- All hosts matched the semantics of [24 example conversations](measurements/orders.json), [87 two-turn episodes](measurements/episodes.json) and [32 single lines](measurements/field.json). Mono exceeded 1 ms P95 on the tutorial and episodes at 1.437 and 1.201 ms. The single lines took 1.195 ms on .NET and 3.964 ms on Mono. Across [eight interleaved launches](measurements/warmup.json), median warm P95 was 0.371, 0.500 and 0.516 ms in .NET, Godot and Mono respectively, at about 12.6, 5.8 and 54.3 ms extra warm-up cost. Cold measurements stand.
- [Model preparation](measurements/adapter.json) and the [upgrade check](measurements/upgrade.json) took about 35.9 seconds initially, 2.2 seconds on reuse and 20.6 seconds after changing only the reader. The last step ran checks without encoding or training again. Check tokenizer and vector compatibility on a model change.
- [Actor habits](measurements/habits.json) compare playback decisions across hosts. [Rehearsal and saves](measurements/rehearsal.json) cover rendered frames, interruption and recovery. The [separate story model](measurements/gestures.json) matched 6 of 12 director choices in the original order. Five choices changed when the order was reversed. Limit it to optional details. Unity checks cover managed code. No valid Editor license was available for Play Mode. Phones and physical hardware remain unverified.
- The first 1280-wide mixer run ended early without enough log data to identify a cause. An unchanged isolated retry and then a complete four-size run passed. [960](measurements/mixing-960.json) · [1280](measurements/mixing-1280.json) · [1440](measurements/mixing-1440.json) · [1920](measurements/mixing-1920.json)

## Verify from the repository root

```sh
python -X utf8 -I -B -S next/verify.py
python -X utf8 -I -B -S next/charts.py --check
python -X utf8 -I -B -S next/build.py --out .artifacts/edge10
python -X utf8 -I -B -S next/verify.py --kit .artifacts/edge10/DevKit
```

The first two commands need Python 3.11 or newer. Build into a fresh directory. Live replay also needs the .NET 10 SDK. Add `--engine` with the Godot console and `--editor` with the Unity 2022.3 executable to the last command for all three hosts. Replay compares every non-timing field. A green build verifies consistency of code, records and replay. Qualification is evaluated separately above.

The [distribution record](distribution.json) lists twelve corrected guides and the new kit digest used by the field checker. All 140 measured runtime files are unchanged. Both Godot projects ran with the original story package and a local fixture with altered name metadata. A wrong manifest was rejected. The model tensors were identical, so the check only demonstrates binding on Windows.
