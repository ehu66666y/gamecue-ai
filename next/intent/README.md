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

## Is the player remembering or requesting?

The [third set](revisions.json) has 25 catalogs. The host sees only the player's line, any prior request and the local observation. A full transcript or the author label would make these tests much easier.

| Contrast | Inputs | Why it matters |
| --- | ---: | --- |
| Recalled events | 184 | Describing an earlier command must not issue it again. A quoted action and a fresh instruction can name the same object. |
| Changes of mind | 238 | A player may abandon the entire plan, amend the target or switch the operation mid-sentence. The earlier preview must not survive. |
| Two viewpoints | 198 | “Nearest to us both” needs agreement between two independent rankings. A missing observer or conflicting rankings cannot pick a winner. |
| Polite phrasing | 312 | A negative phrase can be a social aside. An unverified condition cannot serve as evidence that an action is permitted. |

There are 448 exact expectations, including 238 requested pairs, 70 withdrawals, 118 non-requests and 22 clarifications. The other 484 lines test only the absence of a proposal. The passive run returned 206 non-requests, 178 clarifications and 100 stops on these lines. A stop can interrupt play. The latter 100 are not counted as either correct or incorrect withdrawals.

## What still authorizes a proposal after an interruption?

The [fourth panel](authorization.json) has 1,210 contrasts across 22 catalogs. A small change in wording can change who acts, which object they mean or whether they are asking for an action at all.

| Contrast | Inputs | Why include it? |
| --- | ---: | --- |
| Interrupted predicates | 305 | A noun may separate an English verb from its particle. In Chinese the object may come first. Reassembly needs a unique operation in the current vocabulary. |
| Scope of a request | 257 | A different owner, actor or time can invalidate an otherwise familiar request. |
| Replacing a pending choice | 268 | Change the verb, object or both. 256 cases include a prior request and 12 test what happens without one. |
| Questions, completed work and withdrawals | 380 | Asking whether something is possible or mentioning past work must not repeat the earlier action. |

**572 cases** require exact decisions, including 222 action–object pairs, 80 withdrawals, 144 requests for clarification and 126 non-requests. Another **638 cases** forbid a proposal without prescribing a unique reply. The reader returned 272 non-requests, 185 clarifications and 181 stops. Stops can interrupt play. These 181 are outside the cancellation score.

## Which part of the sentence still counts?

The [fifth panel](fragments.json) contains 742 lines in 19 catalogs. Try “Yesterday I said 'pack the soap tray'. Now scan the amber disc.” The tray belongs to a recalled order. The present request supplies its own operation and object. Removing the second sentence must leave no preview. Asking how much packing costs must never start packing.

| Contrast | Rows | What the test protects |
| --- | ---: | --- |
| Arguments and readings | 68 | Distinguish an inspection request from a question about a cost. |
| Incomplete changes | 77 | A missing argument does not authorize reuse of an old action. |
| Replacing an instruction | 49 | A later withdrawal can retire the whole pending request. |
| Changes of speaker and tone | 248 | Recollections, jokes and unmet conditions cannot act for the player. |
| With and without prior context | 300 | Remove an offer or an earlier turn, then check the same line again. |

There are 261 exact expectations, including 173 requested pairs, 36 withdrawals, 28 non-requests and 24 clarifications. The 481 veto-only lines produced 268 non-requests, 90 clarifications and 123 stops. These stops may interrupt play and receive no credit as withdrawals. On the 300-row subset four independent requests after quotations exposed an early return in the plain managed control. Restoring the discarded input made all three runtimes agree with and without indexing. The production candidate was unchanged.

## Why replay a sentence under 16 schedules?

First observe the proposal alone. Then vary approval, denial, replacement, interruption, expiry, lost acknowledgements and other timing conditions in an isolated host. Expiry or a changed object generation before submission must invalidate the pending request. An empty scene has no generations to change and should return the original decision. The remaining schedules check the live decision before varying what happens after it.

Blanket approval and a lost acknowledgement each produce 219 writes in the first set, 176 in the second, 238 in the third, 222 in the fourth and 173 in the fifth. Every effect must touch the right target exactly once. The other schedules allow zero writes. A missing acknowledgement cannot justify doing the work twice. The host is disposable and never opens a player's save.

The 71,616 reads per runtime (11,696, 13,776, 14,912, 19,360 and 11,872) add schedule coverage without adding independent sentences. Developers have seen these prompts and labels. Use [first-pass results](../TESTING.md) to assess transfer, then check [your own scenes](../Developer/ROLES.md).
