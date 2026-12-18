# Can a sentence cause the wrong action?

[简体中文](README.zh-CN.md) · [Development fixtures](development.json) · [Runner](../test_intent.py) · [Unseen scenes](../TESTING.md)

From the repository root, build once with Python 3.11 or later and the .NET 10 SDK. If the output directory already exists, run just the second command or use a fresh directory for both.

```sh
python -X utf8 -I -B -S next/build.py --out .artifacts/edge10
python -X utf8 -I -B -S next/test_intent.py --kit .artifacts/edge10
```

Add `--engine` and the path to the Godot 4.8 console binary to check GDScript. Add `--editor` and the path to Unity 2022.3 to compile with Unity's tools and run on its bundled Mono outside Play Mode. The runner compares decisions and effects row by row across hosts. Timing can vary.

## What the seven groups exercise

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

## Why replay a sentence under 16 schedules?

First observe the proposal alone. Then vary approval, denial, replacement, interruption, expiry, lost acknowledgements and other timing conditions in an isolated host. Expiry or a changed object generation before submission must invalidate the pending request. An empty scene has no generations to change and should return the original decision. The remaining schedules check the live decision before varying what happens after it.

Blanket approval and a lost acknowledgement each produce 219 writes. Every effect must touch the right target exactly once. The other schedules allow zero writes. A missing acknowledgement cannot justify doing the work twice. The host is disposable and never opens a player's save.

The 11,696 reads per runtime add schedule coverage without adding independent sentences. Developers have seen these prompts and labels. Use [first-pass results](../TESTING.md) to assess transfer, then check [your own scenes](../Developer/ROLES.md).
