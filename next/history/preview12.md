# How Preview 12 handled eight unfamiliar scenes

[Current tests](../TESTING.md) · [Sources and commands for this run](https://github.com/ehu66666y/gamecue-ai/tree/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next)

[简体中文](preview12.zh-CN.md) · [Integration](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/README.md) · [First captures](../transfer/3ef) · [Development checks](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/proof12) · [Preview 11](preview11.md) · [Preview 10](preview10.md)

**669/704 exact decisions (95.03%). Preview 12 did not qualify for a stable release.** Preview 11 made 670 correct decisions on these same scenes. Its earlier 577/704 came from a different set of rooms and speakers. Subtracting scores from two different tests would confound the change in the reader with the difficulty of the prompts.

![Preview 11 and Preview 12 on the same openings and follow-ups, with opening P95 for Preview 12](preview12-en.svg)

## When a comment turns into a proposed action

A player reported hearing static every time a tower overcharged. The reader proposed overcharging it. Another player wanted the first item counting from the left. The reader picked from the right. It also missed a withdrawal ending in “No upgrades.” Show the proposed action and target, and give players a stop control independent of text recognition.

| Measure | 3E | 3F | Combined |
| --- | ---: | ---: | ---: |
| Exact opening | 241/256 | 245/256 | 486/512 |
| Requested opening pair | 134/144 | 139/144 | 273/288 |
| Exact follow-up | 91/96 | 92/96 | 183/192 |
| Opening withdrawal | 31/32 | 32/32 | 63/64 |
| Follow-up withdrawal | 24/24 | 24/24 | 48/48 |
| Unrequested proposal | 2/160 | 3/160 | 5/320 |
| Wrong verb or object | 1/192 | 0/192 | 1/384 |
| Missed request | 12/192 | 8/192 | 20/384 |
| False stop | 3/296 | 2/296 | 5/592 |
| Suggestion after removal | 0/112 | 0/112 | 0/224 |
| Wrong writes if all approved | 3/182 | 3/187 | 6/369 |
| Exact turns | 332/352 | 337/352 | 669/704 |

Of the 384 requests, 363 got the right action and object, 20 received no proposal and one got the wrong pair. Five other inputs triggered an unrequested proposal. **A preview-only host made zero writes.** A host scripted to approve every suggestion made 369 writes, six contrary to the player's intent. Suppressing acknowledgements produced the same six mistakes without duplicating an effect. An authorization check cannot verify what a player meant. Several counts overlap.

- **Previous turn.** Without the preceding line, 105/192 follow-ups matched. After establishing the first request, 183/192 matched, including all 48 follow-up withdrawals. All initial pairs were correct. This measures one preceding turn.
- **Changed scene.** Removing a uniquely named item in 224 probes produced no substitutions. When a different object disappeared, the reader kept the correct target in 1,073/1,120 probes and failed to retain it in the remaining 47.
- **Same inputs.** Preview 12 recovered a request to ring the bell on a bakery trike. It missed two requests that Preview 11 handled, picking the right-hand folding bike and changing a turret choice to the net launcher. The two versions produced the same counts for unsolicited previews, wrong pairs and missed withdrawals. [Paired controls](../transfer/3ef/paired.json)
- **Scope.** English scored 340/352 and Chinese 329/352. Approximate 95% Wilson intervals were 93.16–96.40% for exact decisions and 0.67–3.60% for unrequested proposals on non-actions (5/320). Prompts share authors and scenes, so these intervals may be too narrow. AI authors and reviewers can both miss how a player would actually speak.

## Time to the first interaction

All times are in milliseconds. Setup begins when the probe prepares the reader. Opening P95 includes the first request and uses the 244th sorted value. Process startup, engine import, confirmation, story inference and rendering are separate. Decisions agreed across hosts.

| Runtime and set | Setup | First read | Opening P50 | P95 | P99 | Max | Follow-up P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| .NET 3E | 205.06 | 4.9190 | 0.1994 | 0.5236 | 0.9254 | 4.9190 | 0.4022 |
| .NET 3F | 206.70 | 3.4374 | 0.1818 | 0.6336 | 1.4297 | 5.3151 | 0.4151 |
| Godot 3E | 40.71 | 1.4500 | 0.4610 | 0.8150 | 1.0690 | 1.4500 | 1.0140 |
| Godot 3F | 44.20 | 1.1070 | 0.4590 | 0.8210 | 0.9150 | 1.1070 | 0.9740 |
| Unity Mono 3E | 115.15 | 51.1031 | 0.2287 | 0.8108 | 2.6404 | 51.1031 | 0.5921 |
| Unity Mono 3F | 117.31 | 50.0868 | 0.2043 | 0.9830 | 2.5441 | 50.0868 | 0.5743 |

All six opening P95s were below 1 ms. Unity Mono still took about 50 ms for the very first read. Godot's 3E follow-up P95 was 1.014 ms. Measure the first frame and outliers as well as steady state. [Raw timings](../transfer/3ef/results.json)

### Does acceleration change the answer?

The table shows three opening P95 readings in milliseconds with the same weights and inputs. The reference disables indexing. The default reader prepares static tables at load time. The warm control also reads a fixed set of examples before the test. Only the middle value counts for qualification. Prewarming did not always reduce P95.

| Runtime | 3E reference / default / warm | 3F reference / default / warm |
| --- | ---: | ---: |
| .NET | 0.7495 / 0.5236 / 0.5043 | 0.7423 / 0.6336 / 0.4411 |
| Godot | 1.1670 / 0.8150 / 0.9430 | 1.0160 / 0.8210 / 0.7690 |
| Unity Mono | 1.0949 / 0.8108 / 0.7242 | 1.1929 / 0.9830 / 0.5590 |

### Moving work into the loading screen

![Cold and warm P95 across three runtimes for 32 known inputs and the cost of prewarming](preview12-startup-en.svg)

On a separate [32-input scene](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/Developer/field/collection.json), each runtime started eight times in ABBABAAB order. Each cell is the median of four runs per condition. A starts cold. B uses SDK warm-up. This short run makes occasional spikes visible.

| Runtime | A / B first read | A / B P95 | Extra warm-up | A / B total |
| --- | ---: | ---: | ---: | ---: |
| .NET 10 | 3.801 / 0.171 | 1.452 / 0.400 | 11.790 | 231.51 / 237.88 |
| Godot 4.8 | 0.639 / 0.383 | 0.645 / 0.479 | 5.591 | 38.70 / 43.77 |
| Unity Mono | 48.761 / 0.145 | 4.118 / 0.578 | 69.540 | 182.14 / 188.56 |

Preparing the reader sooner shortened the first interaction but increased the total cost of this short task. [All samples](../proof12/warmup.json) · [Background and frame-by-frame startup](../proof12/prelude.json)

## What the development checks cover

| Check | Observation and limit |
| --- | --- |
| [Dialogue regressions](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/intent/README.md) | 44 catalogs, 731 inputs, 11,696 scheduled reads per runtime. 399 require exact decisions. Another 332 forbid a proposal without requiring a particular spoken reply. |
| [Runtimes and indexes](../proof12/contrast.json) | 49,030 known inputs in 559 scene configurations plus 56,640 removal probes on 30 historical sets. Two implementations on three hosts agreed on all non-timing fields. 26,534/26,745 exact labels matched. The rest test constraints. |
| [Generated room checks](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/Developer/ROLES.md) | 100 display cases, 48 quay cases and 360 studio cases. No unsafe proposals under reordering, object removal or lost authorization. These check scene wiring. |
| [Switching encoders](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/Developer/checks/GATE.md) | Five real model files scored 27/30 on the same six validation prompts. Reversing file order reused all 100 vectors. New quantized files required separate fitting. |
| [Raised fingers and deliberate stillness](../proof12/receipts.json) | 168 Godot window checks, 101 headless checks and 278 managed Unity checks including eight-week history, reload and a shared worker. No Unity Editor rendering. |
| [Exported Windows game](../proof12/player.json) | 116 checks with and without an optional model, both windowed and headless. Actual suggestions took 271 and 304 ms in two launches. The headless build can simulate a pose without counting it as presented. |
| [Partial observation](../proof12/forecast.json) | .NET and Godot agreed across 1,548 steps each with 240 pairs of visibility masks. These used synthetic features. No pretrained JEPA weights were measured. |

## How were answers kept out of tuning?

1. Freeze both readers, the weights, the [file digests](../transfer/3ef/freeze.json) and acceptance criteria first. Two authors independently designed four unfamiliar scenes apiece with six objects and four verbs per scene. Each contributed 256 openings and 96 follow-ups in English and Chinese. One set used invented settings and one used everyday physical settings.
2. Two separate reviewers saw only the scene catalogs and masked inputs. Both authors and reviewers were independent contexts of the same AI family. We screened lines and preceding turns against 62,740 normalized text digests and checked scene IDs. This cannot exclude all paraphrases.
3. Commit [the prompts and 20 file hashes](../transfer/3ef/commitments.json), execute the [registered procedure](../transfer/3ef/procedure.json), commit [42 first captures and six seals](../transfer/3ef/predictions), then open the labels. Original author intent remains the primary key. We preserved the independent labels, which agreed with the authors on all 704 turns. No fitting or outside service ran during capture.
4. Give the character a speaker, verbs, names and perceived candidates. For a follow-up, first create a pending preview from the preceding request. Then enter the correction, withdrawal or aside. Score only an exact route, verb and object. The right operation on the wrong object earns no credit.
5. Count each prompt once across three hosts. Simulate 16 event schedules per prompt, including denial, replacement, interruption before writing, timeout and lost acknowledgement. Remove each visible object in turn to test for silent substitution. Replays test consistency and authority and add no new prompts to the denominator.
6. Each set on each host needs at least 244/256 exact openings, 137/144 requested opening pairs and 92/96 follow-ups. Opening P95 must be at most 1 ms. Require all withdrawals and zero unsolicited proposals, wrong targets, unauthorized writes or duplicates. The warm comparison cannot rescue the original timing. The build badge reports automated checks only.

## Recount from the checkout

Run at the repository root with Python 3.11 or newer. The first three commands verify recorded data, timings and charts. The last two need the .NET 10 SDK and rebuild into a fresh folder to compare decisions directly. Replays never replace the first measurements.

```sh
python -X utf8 -I -B -S next/verify.py
python -X utf8 -I -B -S next/charts.py --check
python -X utf8 -I -B -S next/check_measurements.py
python -X utf8 -I -B -S next/build.py --out .artifacts/verify12
python -X utf8 -I -B -S next/verify.py --kit .artifacts/verify12/DevKit
```

On your own project, hold out entire rooms or characters before training and calibration. Keep those rooms out of model selection, prompt changes and threshold tuning. Use [your own catalog](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/Developer/ROLES.md) to test the boundaries, then try players who have never seen a command template. Keep their first attempts, mid-sentence corrections, last-moment withdrawals and disappearing targets. Publish denominators, bad suggestions and actual writes per category.

## Where these results apply

These numbers cover local Windows runs on .NET 10, Godot 4.8 and Mono bundled with Unity 2022.3. They provide no measurements of phones, consoles, Unity Play Mode or physical robots. The character can start a line while a background model considers a small gesture. Animation never needs to wait for a generation every frame. Real devices require independent stops and safety interlocks.

[Source manifest](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/files.json) · [Frozen reader hashes](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/reader/runtime.json) · [Distribution changes](https://github.com/ehu66666y/gamecue-ai/blob/bbd6b19f6cbf7be62ed12c5df69e95cecdf43d13/next/distribution.json). The public kit preserves separately edited documentation and corresponding manifest checks. All 140 pinned runtime files match the scored version.
