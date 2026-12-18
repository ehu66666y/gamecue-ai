# Can a sentence cause the wrong action?

[简体中文](README.zh-CN.md) · [Development fixtures](development.json) · [Runner](../test_intent.py) · [Unseen scenes](../TESTING.md)

From the repository root, build once with Python 3.11 or later and the .NET 10 SDK. If the output directory already exists, run just the second command or use a fresh directory for both.

```sh
python -X utf8 -I -B -S next/build.py --out .artifacts/edge10
python -X utf8 -I -B -S next/test_intent.py --kit .artifacts/edge10
```

Add `--engine` and the path to the Godot 4.8 console binary to check GDScript. Add `--editor` and the path to Unity 2022.3 to compile with Unity's tools and run on its bundled Mono outside Play Mode. The runner compares decisions and effects row by row across hosts. Timing can vary.

## The seven groups in the first set

| Group | Inputs | Failure to catch |
| --- | ---: | --- |
| Multiword actions | 80 | A quantity, object or time can split a phrase. Losing its ending can change the action. |
| Object categories | 106 | Rank by direction within the named category. A missing item must not silently turn into its neighbor. |
| Request scope | 86 | A condition, report or late correction can change who is being asked to do what. |
| Speaker and listener | 120 | Using a companion's name does not make every clause a command for them. |
| Verb or object | 108 | In “Open the lock, cancel that now,” lock is the object and the last clause withdraws the request. |
| Particles | 151 | “Turn the switch off” asks for power off. Never propose rotation when power off is unavailable. |
| Prior turn | 80 | A player can reuse a target, switch actions, make small talk or retract the previous request. |

The 44 catalogs cover 731 inputs. We check an exact decision on 399 inputs, including 219 action and target pairs, 118 withdrawals, 58 asides and 4 requests for clarification. The other 332 specify only **no proposal**. They admit more than one response, so the test reports clarification, no request and cancellation separately. Counting every abstention as full understanding would overstate accuracy.

## Which person, place or part?

The [second set](referents.json) adds 48 scene descriptions and 861 turns. A new prompt can change the listener, name a smaller part of a previous target or simply describe something that happened. Each pair of examples changes as little as possible.

| Group | Inputs | What can go wrong |
| --- | ---: | --- |
| Point of view | 128 | Nearest to the speaker and nearest to the companion can be different objects. An absent observer is insufficient evidence. |
| Reports | 128 | A past action, quotation or conditional can share words with a live request. |
| Verb forms | 74 | A different verb ending can change whether the player is describing an event or asking for one. |
| Context vetoes | 273 | These cases check only whether the system offers an unrequested action. |
| Changes of speaker and intent | 164 | A sentence can retract the first request, amend it or continue talking to someone else. |
| Objects, parts and owners | 94 | A component can be hidden or disabled while its parent remains visible. Reusing the parent would select a different target. |

There are 292 exact expectations in this set, including 176 requested pairs, 34 cancellations and 82 non-requests. Of the other 569 turns, the passive run returned 225 clarifications, 297 non-requests and 47 cancellations. These last 47 could interrupt play. The annotations specify only that no action should be proposed. They do not determine whether those stops are appropriate. The [component check](../Developer/parts/README.md) reuses the same 94 cases and reverses the item lists. Do not add those replays to the sample size.

## Why replay a sentence under 16 schedules?

First observe the proposal alone. Then vary approval, denial, replacement, interruption, expiry, lost acknowledgements and other timing conditions in an isolated host. Expiry or a changed object generation before submission must invalidate the pending request. An empty scene has no generations to change and should return the original decision. The remaining schedules check the live decision before varying what happens after it.

Blanket approval and a lost acknowledgement each produce 219 writes in the first set and 176 in the second. Every effect must touch the right target exactly once. The other schedules allow zero writes. A missing acknowledgement cannot justify doing the work twice. The host is disposable and never opens a player's save.

The 25,472 reads per runtime (11,696 and 13,776) add schedule coverage without adding independent sentences. Developers have seen these prompts and labels. Use [first-pass results](../TESTING.md) to assess transfer, then check [your own scenes](../Developer/ROLES.md).
