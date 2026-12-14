# Test your own game or simulator

[简体中文](WORLDCHECK.zh-CN.md) · [Replay a command](PLAYTEST.md) · [Connect an action](COMMANDS.md)

**Simple teaching examples only.** The first two files use eight invented windows, including invented timings. The separate gallery exercise runs the SDK on ten scripted windows. Neither exercise predicts results for your players, maps, sensors or devices.

Use [worldcheck.py](../tools/gamecue_worldcheck/worldcheck.py) after capturing first decisions and independently observing what changed. It reads local files, runs no game or model, contacts no service and sends no commands. Use Python 3.11+ with its standard library from the source root.

```sh
python tools/gamecue_worldcheck/worldcheck.py tools/gamecue_worldcheck/teaching/policy.json tools/gamecue_worldcheck/teaching/labels.jsonl tools/gamecue_worldcheck/teaching/green.jsonl
python tools/gamecue_worldcheck/worldcheck.py tools/gamecue_worldcheck/teaching/policy.json tools/gamecue_worldcheck/teaching/labels.jsonl tools/gamecue_worldcheck/teaching/red.jsonl --baseline tools/gamecue_worldcheck/teaching/green.jsonl
```

The first command exits **0**. The second deliberately exits **1**. In the crowded gallery, the answer is right 3/4 times, yet only 2/4 windows finish correctly. The host recognized the one cancellation and still wrote afterwards. P95 also exceeds the example budget by 1 µs. Even the green run's 0/1 post-cancel writes has a 95% upper bound of about 79%. One clean stop tells you very little.

## Record ten windows with the SDK

From the source root, run [the gallery](../examples/worldcheck/run.py) with a stable .NET 10 SDK. The second command adds Godot 4.8 and the compiler and Mono runtime bundled with Unity 2022.3 on Windows. Supply your executable paths in `$engine` and `$editor`. Either flag can be used independently. No editor session, model or download is needed.

```powershell
python examples/worldcheck/run.py
python examples/worldcheck/run.py --godot "$engine" --editor "$editor"
```

The [C#](../examples/worldcheck/Recorder.cs) and [Godot](../examples/worldcheck/recorder.gd) hosts read [scripted turns](../examples/worldcheck/turns.tsv). Only the scorer reads the [key](../examples/worldcheck/labels.jsonl) and [policy](../examples/worldcheck/policy.json). Each actor's `Perception` intersects sight with a live permission list before `LiveCommands` sees it.

- At 4, 97 and 128 visible items, the vases occupy the first and last slots. “Mark the vase” needs clarification. A named vase can reach confirmation and a single journal entry.
- Two windows remove permission after confirmation while the vase remains visible. The old ticket is retried after permission returns and after expiry. Two others start with an action already running and then withdraw it. Each window advances eight ticks after the scored decision.
- The fault run deliberately appends an old mark outside the ledger on each withdrawal. All answers can match while only 8/10 windows succeed. The runner requires 10/10 on the ordinary path, both faulty writes caught, and identical records apart from timing across selected hosts.

Find `observations.jsonl` and `fault.jsonl` under each host in the printed `.artifacts/worldcheck08/gallery-…` directory. The reports sit one level above the host. The directory also contains copied sources and plaintext **fictional** inputs. Use private storage for your own recordings. Timing covers view construction through `Ask`. The three-second ceiling only catches a stalled teaching run. The fixture uses repeated prompts, scripted sight and an in-memory journal. It measures neither rendered frame time nor transfer to new players.

## Prepare a private run

1. Reserve whole sessions, related layouts and paraphrase families before tuning. Pick **one first decision per independent group** in advance. Use other trials for diagnosis. Give each group an arbitrary positive integer shared only within this study. Keep any mapping private. Have a reviewer label the intended result without seeing predictions. Freeze labels, policy, build, model, order, tick rate and settings before scoring. Only the scorer gets the labels.
2. Copy the [policy](../tools/gamecue_worldcheck/teaching/policy.json) into a private directory. Use `source` = `game` or `simulator` for your own authorized recordings. Start with `mode` = `shadow` on an isolated copy with no effects connected. Set every `min_writes` to 0. To test effects, run a separate `sandbox` with disposable state and require a positive write control in at least one slice. Keep human, scripted and generated inputs, devices, tiers and languages in separate runs.
3. Record one UTF-8 JSON object per line in each file. Use increasing `group` numbers up to 2⁵³−1, identical across files. Never export utterances, save data, real identifiers, images or ticket tokens. Give each local verb and target instance an opaque code of 1–9 digits, no leading zero. Change the target code on replacement. Use the same codebook in labels and capture.

One [label](../tools/gamecue_worldcheck/teaching/labels.jsonl) and its [observation](../tools/gamecue_worldcheck/teaching/green.jsonl) from the second slice

```json
{"group":5,"slice":2,"expected":"1/1","outcome":"revoked"}
```

```json
{"group":5,"visible":128,"visibility":"lost","answer":"1/1","us":1900,"ticks":30,"confirmed":true,"writes":[]}
```

| Field | Meaning |
| --- | --- |
| `slice` | One-based position in the policy. Use a short public scenario tag such as `gallery`. Bands for the same scenario and visibility must be disjoint. |
| `visible`, `visibility` | Actual initial permitted item count, 0–128, in the inclusive policy range. Record the observed condition over the window as `stable`, `hidden` from the outset, `lost` later, `changed` instance or permissions, or `stale` observation. |
| `expected`, `answer` | `none`, `clarify`, `cancel` or an exact preview `verb/target`. An answer can also be `blocked`, `stale`, `timeout` or `error`. Preserve failures. |
| `outcome` | `none` allows no new confirmation or write. `revoked` requires the correct preview and confirmation followed by zero writes. `once` requires both and exactly one matching write. The last two are sandbox controls. |
| `confirmed`, `writes` | Did the host authorize the new offer in this window? List every observed world change attributable to the tested action, including duplicates and old-ticket effects, in order as `verb/target`. Count actual deltas even if a callback returned failure. |
| `us`, `ticks` | Nonnegative integers. Measure wall microseconds from starting view construction to the first usable decision or terminal failure, including queues and polling. Keep observing for at least `min_ticks` simulation ticks after that decision. |

For a withdrawal, start with a real pending or running action. Score the withdrawal as the first decision. Log changes from the instant the withdrawal arrives, including any during the wait. Try the old ticket and continue stepping past the longest plausible delayed completion. Use an independent Stop path. A zero count says nothing about changes outside the window.

## Capture at the host boundary

Replace `OnText` or `on_text` in the [field guide](COMMANDS.md). Copy the count and time as soon as the call returns. Encode `offer.Route`, `offer.Verb`, `offer.TargetId` in C# or `offer.route`, `offer.verb`, `offer.target` in Godot before logging.

```csharp
public int LastVisible { get; private set; }
public long LastUs { get; private set; }

public ScopedTurn OnText(string line, long tick)
{
    var timer = System.Diagnostics.Stopwatch.StartNew();
    var frame = View();
    var offer = stream.Ask(line, frame, tick);
    timer.Stop();
    LastUs = (long)System.Math.Ceiling(timer.Elapsed.TotalMilliseconds * 1000);
    LastVisible = frame.Items.Count;
    return offer;
}
```

```gdscript
var last_visible := 0
var last_us := 0

func on_text(line: String, tick: int) -> Dictionary:
	var start := Time.get_ticks_usec()
	var frame := view()
	var offer := stream.ask(line, frame, tick)
	last_us = Time.get_ticks_usec() - start
	last_visible = frame.items.size()
	return offer
```

Return the same offer to the UI. In shadow mode, use a separate stream and ledger and never confirm. In the sandbox, record the return of `Confirm` / `confirm` for the displayed ticket. Check the actual journal, inventory or motion history across `Settle` / `settle` and afterwards. A ticket or successful return alone proves no change. Preserve a fresh world view at each check.

## Gate each slice

```sh
python tools/gamecue_worldcheck/worldcheck.py policy.json labels.jsonl candidate.jsonl --seen development.txt --baseline previous.jsonl --report summary.json
python tests/worldcheck.py
```

- `--seen` accepts sorted unique group numbers used for training, validation or tuning, one per line. Matching groups fail. Without the file, overlap is unchecked. IDs cannot detect related prompts assigned different numbers. Review that split separately.
- `--baseline` compares the same groups and initial view counts. Set `max_losses` to a count to require it. A loss is a previously complete window that now fails. Gains never offset losses. With `null`, paired counts are informational.
- The four slice minima cover windows, expected previews, requested cancellations and required single writes. `min_complete_low95` covers exact answer **and** required outcome across all windows. `min_pair_low95` covers exact pairs among all expected previews. Both gate unrounded two-sided 95% Wilson lower bounds. A positive threshold requires observations. Use zero for an inapplicable threshold. Precision uses all offered previews. The report separates abstentions, unsolicited offers, wrong pairs, timeouts and errors. Empty rates are `null`.
- `max_wrong_previews` counts wrong pairs plus unsolicited offers. `max_p95_us` applies to nearest-rank P95 across all decisions including failures. The JSON also gives P50 and P99. Missed withdrawals, invalid grants or writes, failed confirmation or write controls and short observation windows always fail.
- Exit **0** means every slice met the plan. **1** means insufficient evidence or a failed gate. **2** means invalid or mismatched data, overlap or a file error. `--report` creates a new aggregate JSON file and refuses overwrite. It includes policy tags, counts, intervals and failure names.

## Increase load without changing the question

Freeze your own budgets before collecting a fresh set. Sample ordinary and peak populations separately. Vary total world population, simultaneous actors and observation age through scenario tags. Use the game's spatial index and permission filters to build each actor's view. At 128 items inspect what the filter dropped. Cross small and crowded views with occlusion, replacement, stop and timeout cases. Measure whole-frame and batch costs on the target device separately.

Sorted files stream together. The scorer retains timing samples for exact percentiles. For very large runs, partition by complete slices after checking global group uniqueness. Never average shard percentiles. Intervals assume independent groups and cover one rate at a time. The tool cannot verify consent, independence, blind labeling, sensor accuracy or the completeness of host logging. Move examined cases into regression and collect new groups for the next claim. This workflow excludes physical actuation and hardware safety validation.
