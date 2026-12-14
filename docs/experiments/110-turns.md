# “Wait for me there” cancelled the trip

**How a Godot companion got 79 of 110 follow-ups right, lost three answers it used to know, and offered to light a stove nobody asked for**

[LSM](https://github.com/ehu66666y) · GameCue AI v0.6.0 · Experiment recorded 13 December 2026 · [简体中文](110-turns.zh-CN.md)

Mei has two umbrellas in front of her. You've asked for one. She's waiting for you to tell her which.

> Head over to the door and wait for me there.

In 116 microseconds the game cancelled your request. Mei stayed where she was. The word *wait* belonged to the end of a trip. The code treated it as an instruction to stop right now.

That was [case 2](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/benchmarks/results/2026-12-13-field/trials.csv#L3). Case 24 gave almost the same instruction in Chinese, “往门那头走，走到门口停” (“Walk over to the door and stop when you get there”). This time the game offered the right trip.

Both answers came from the same build. The difference is a useful place to start debugging a companion. Before measuring how fast a character answers, decide what the player can still do after that answer.

## A room with one decision pending

Rain House is a small playable Godot scene. An **adapter** turns a sentence into a game decision. It can propose an object, ask for clarification, cancel, acknowledge a remark without acting, or select an authored reply. A proposed action appears as a **preview**. The player still has to confirm it.

Every test resets the room, asks for an umbrella and waits for the same two-way choice. The player is on the left and Mei is on the right. In 56 cases red is closer to the player. In the other 54 blue is closer. We score the resulting object or reply ID exactly. A fluent sentence with the wrong ID gets no credit. No points for holding still when the player asked for a trip, either.

An independent AI agent wrote 112 synthetic inputs from the scene description without seeing the implementation or earlier tests. Two normalized full strings already existed in the reference data, “红伞” and “蓝”. That left **78 Chinese and 32 English turns**. Similar meanings can still overlap. There were no player recordings or independent human judges. [The protocol and input digests](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/benchmarks/field.lock.json) were [committed](https://github.com/ehu66666y/gamecue-ai/commit/12fa5b7) before [the code freeze](https://github.com/ehu66666y/gamecue-ai/commit/467e4c3). Both commits were pushed together, so this is a local sequence of events without an independent timestamp.

## Forty fixes, three regressions

The designated comparison uses the first **Review** pass of two adapters from the 0.6 development cycle. The [earlier adapter](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/godot/demo/room_turns.gd) matched **42/110**. The [new session](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/godot/demo/companion_session.gd) matched **79/110**, a gain of **33.6 percentage points**. Both got 39 right. Both missed 28, sometimes with different consequences.

![Each mark represents a matched pair. Both right 39, newly correct 40, regressed 3, both wrong 28. Umbrellas account for 13 fixes and two regressions.](110-paired-en.svg)

The biggest gain came from choosing umbrellas. “Right one, thanks Mei” in the cabin (#40) selected blue. “右手边那把伞给我，谢了哈” in the loft (#21) selected red. The host maps the side to a position, checks the available objects and resolves the color in that room. Both had failed before. Another ten fixes came from routing greetings and questions to written replies. “what are we having for brekkie in the morning?” (#109) now found the breakfast fact.

Look at the *door* row, though. Both versions scored 4/8. A total alone hides a swap. The session learned #24 and lost #98. Here are all three regressions, with the smallest useful clue from [the routing code](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/godot/demo/companion_session.gd#L101-L179).

| Case | What the player said | Earlier → session | What got in the way |
| --- | --- | --- | --- |
| 50 | The one right next to you looks good. I'll take it. | Red → no action | “looks” marks the whole message as narration. The last sentence makes a choice. |
| 69 | whichever one's closer to me pls | Red → clarify | “whichever” suggests indecision, even with a unique nearest object. |
| 98 | 我好像听见敲门声了，你到门口看看 | Door → no action | “I think I heard a knock” contains 好像. The narration check also suppresses “go check the door”. |

These explanations come from inspecting the frozen rules against the recorded outputs. The capture stores the result and route, without a trace of each internal branch.

## Read the 31 errors from the player's side

The matrix below contains every miss once. Find case 48 at the intersection of **Umbrella** and **Cancel**. That means the expected answer was an umbrella and the game discarded the offer. Cells list case numbers. The margins show totals.

![The 31 missed cases grouped by expected and observed decisions. Nine received no action, six clarification, four cancellation, eleven unknown and one a stove preview.](110-misses-en.svg)

**Nineteen requests never got a preview.** Of 48 concrete requests, 29 selected the right target. The other 19 went three ways.

| Observed | Case IDs | What to investigate |
| --- | --- | --- |
| No action · 9 | 32, 35, 47, 50, 52, 58, 65, 98, 100 | Long color choices lose the short-answer shortcut (#32, #52). Descriptive words and reports precede actual requests (#35, #47, #50, #65, #98). The two polite questions (#58, #100) fall outside the accepted forms. |
| Clarify · 6 | 29, 30, 57, 69, 78, 94 | Competing subjects, colors or directions remain in scope. In #29 the player repeats “red” and mentions going out the door. In #78 they correct “left” to “right”. In #69 there is enough geometry to decide. |
| Cancel · 4 | 2, 33, 38, 48 | A stop phrase in one part of a sentence wins over the requested action in another. |

The four cancellations are worth reading side by side. #2 contains **wait**. In #33 **等下** postpones the umbrella decision so Mei can light the stove. In #38 **别忙** asks her to leave the umbrella alone and light the stove instead. In #48, “红的好了，啊**等等**，换成蓝的” (“Red, okay, wait, switch to blue”), the player has already supplied the replacement.

The [phrase list](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/godot/data/phrasing.json) includes all four triggers. The [correction block](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/godot/demo/companion_session.gd#L111-L125) can narrow the color to blue, but the following cancellation check still scans the **whole message**. A useful fix to test would keep track of which clause a correction replaced. Simply adding more synonyms for “blue” would leave the cancellation intact.

**Eleven replies landed in unknown.** Three inputs called for clarification (#6, #72, #106). Three requested cancellation (#16, #17, #88). The rest were greetings (#10, #27, #90), a forecast (#59) and breakfast (#107). “Morning, Mei!” missed even though the phrase list includes “good morning”. The choice remained available for all 34 intended side conversations, including these five missed replies. Preserving the choice and answering the question are separate tests.

Cancellation failed in both directions. Mei accepted **five of eight** intended cancellations, yet only **five of nine** emitted cancellations were wanted. In #88 “停停停，先啥都别干” (“Stop, stop, stop, don't do anything yet”), the exact repeated-stop form has extra words after it. The [stop-prefix check](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/godot/addons/gamecue_ai/side_dialogue.gd) also expects a separator after the first stop. This started from a pending choice. An emergency stop during movement needs a separate test and a dedicated control.

**One reply invented a task.** In #67 the player says “我自己会生炉子，小时候家里就有一个” (“I know how to light a stove. We had one at home when I was little”). The sentence supplies both 炉, the stove, and 生, a verb for lighting it. It passes the [action check](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/godot/demo/companion_session.gd#L184-L193). The stove preview displaced the umbrella choice. The report's zero lost offers applies to the 34 side conversations. This case was scored as narration.

That leaves two very different numbers for the same feature. **29/30 previews were right when offered. Only 29/48 requested previews appeared.** The sole unsolicited preview came from 62 inputs that asked for no concrete action. The runner never confirmed a preview. It observed zero starts, movement or inventory/fire changes in its limited check, which included three simulation steps. It cannot tell us what a player would confirm by mistake.

## P95 dropped while 83 replies got slower

| First pass | Earlier → session correct | Median, ms | P95, ms |
| --- | ---: | ---: | ---: |
| Review | 42 → 79 | 0.107 → 0.163 | 13.484 → 0.421 |
| Intent | 42 → 79 | 0.105 → 0.161 | 13.477 → 0.418 |
| Offline | 31 → 79 | 0.097 → 0.157 | 0.346 → 0.415 |

Pair the Review timings by case. **83 got slower, 26 faster, one tied** at microsecond resolution. The earlier adapter took over 1 ms on exactly 14 sentences. Eleven recorded `model` and three `rejected`. All 14 now say `authored`, all 14 got faster, and all 14 found the correct fact. The three newly correct ones were #8, #14 and #77.

P95 is the 105th value in the sorted list of 110. Removing a 14-case retrieval tail dramatically changes that value. The offline comparison tells the other half of the story. With no retrieval tail to remove, P95 rose. Review had BGE Small Chinese and Qwen2.5-0.5B-Instruct available. **No test sentence launched the decoder worker.** The new adapter produced the same labels across all three configurations. This experiment measures how the host chooses its route.

The [runner](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/godot/tests/field.gd) timed submission through settled reply, including errors and callback waits. The first Review session waited 1,433.412 ms for startup and 166.649 ms for idle prefill outside that timer. Rendering, player confirmation and travel were also excluded. Godot 4.8 ran headless on Windows x64, capped at 60 FPS with four native runtime threads. The session always ran first in each pair. Cache state and scheduling can affect these single-machine timings.

## Reproduce the comparison

From a [v0.6.0 source tree](https://github.com/ehu66666y/gamecue-ai/tree/v0.6.0), run these checks with Python 3.11 or later. They use the published records offline.

```sh
python benchmarks/field.py --check
python benchmarks/field_audit.py --check
python benchmarks/field_audit.py --json
```

To check the timing explanation independently, run this from the same directory in Python.

```python
from collections import Counter
from pathlib import Path
import json

folder = Path("benchmarks/results/2026-12-13-field")
def first(adapter):
    path = folder / f"generate-{adapter}-1.json"
    return json.loads(path.read_bytes())["rows"]

pairs = list(zip(first("baseline"), first("candidate"), strict=True))
print(Counter("slower" if b[1] > a[1] else "faster" if b[1] < a[1] else "tie"
              for a, b in pairs))
print(Counter((a[2], b[2]) for a, b in pairs if a[1] > 1000))
```

For a fresh capture, follow the [staging instructions](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/docs/SESSION.md#reproduce-or-inspect-offline). In PowerShell set `$engine` to Godot 4.8 and `$kit` to the unpacked Review staging project containing the native DLLs, manifest and both matching GGUF files. The packed player alone lacks this layout. Choose a new output directory.

```powershell
python benchmarks/field.py --engine $engine --kit $kit --out ../rain-house-run
python benchmarks/field.py --check --out ../rain-house-run
```

Three runs per adapter and configuration gave 1,980 observations of **110 distinct inputs**. Repeated labels were stable. The descriptive 95% Wilson interval for 79/110 is 62.8–79.4%, assuming independent trials. Shared wording and one synthetic room weaken that assumption. No estimate of real player accuracy follows.

## Give the companion a habit without granting it a new power

Consider a crowded port in an open-world simulation. A porter hears someone mention a stove. He can turn his head toward the voice for half a second without changing his route. If he drops a crate to go light a fire, a mistaken interpretation now affects the inventory, his job and anyone waiting in the queue.

A design to test is to separate what the actor sensed, what habit they might express and what the simulation permits. Only offer cues the actor could see or hear. Let personality choose a glance, a nod or a slight dip of the umbrella. Suppress the gesture if both hands are busy, cancel it on interruption and put repeated reactions on cooldown. Keep movement, object claims and inventory changes under the simulation's explicit checks. For distant actors, advance their schedule without animating every glance. This room test measures none of the crowd or animation costs.

For the next test, keep these 110 as regression cases. Write fresh pairs that move the same word between clauses. Compare “Wait here” with “Go to the window and wait there”. Log which offer survives, which target is proposed and what the world actually changes. That makes it possible to spot a companion that gets faster by cancelling the trip.

[All paired rows](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/benchmarks/results/2026-12-13-field/trials.csv) · [Environment and hashes](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/benchmarks/results/2026-12-13-field/environment.json) · [Figure generator](render.py) · [Authorship and AI assistance](https://github.com/ehu66666y/gamecue-ai/blob/v0.6.0/AUTHORS.md)

LSM used AI assistance for parts of the implementation, tests, analysis and writing. The examples above are synthetic. The outputs are from the archived Godot runs.
