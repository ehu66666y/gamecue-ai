# Does the character still pick the right moment to gesture?

[中文](BEATS.zh-CN.md) · [Swap matrix](SWAP.md) · [Story interface](local_story/README.md) · [Developer kit](README.md)

After replacing the story model, check its reply format and deadlines. Then replay the same scenes to see when it interrupts a quiet line or misses a cue. This step reuses unchanged command heads, animation weights, dialogue and indexes. Players never run these commands.

## Agree on the performance first

[The parcel desk](beats.json) contains 12 teaching beats. The writer wants a raised finger on the first explanation. After the same motion three times in 15 seconds, a nod or stillness may read better. Copy the sheet outside the kit, use your own situations and lock acceptable outcomes before trying any providers.

| Field | What to supply |
| --- | --- |
| `id` | Unique row ID. Stays on the client. |
| `scene`, `plot`, `beat`, `tone` | Abstract markers for the situation, progress, current intent and delivery available to the character. |
| `traits`, `choices` | Up to eight traits and one to eight cosmetic gesture IDs. Keep the order fixed. The names `still` and `none` are reserved for gestures. |
| `played` | Zero to six of the listed gestures, oldest first. Repeats allowed. A fresh actor starts each row. Simulated receipts arrive five seconds apart, with the last one five seconds before the query. The actor allows repeats so the model can decline them. |
| `accept` | A nonempty list of choices the writer would accept, such as `["still"]`, `["index_raise"]` or `["still","small_nod"]`. The provider never receives this list. |

Use exactly these fields. All markers start with a lowercase ASCII letter and contain only lowercase letters, digits or underscores. Limit each to 32 characters. A sheet has 1–64 rows and at most 128 KiB. Keep real names, saves, tokens, player transcripts and privileged story state out. By default the tool makes at most one request per beat to the selected `127.0.0.1` service. Check how that service handles the markers. The tool never downloads or switches weights.

## From an intact DevKit

Use Python 3.11+, the .NET 10 SDK and a running [LocalStory endpoint](local_story/README.md). Replace the example names and port. Record a baseline once, then switch providers. With an existing report, start at the second command. Comparison works offline.

```powershell
python -I -B -S compare_beats.py run --sheet beats.json --port 8080 --model old-model --out ../old.json
python -I -B -S compare_beats.py run --sheet beats.json --port 8080 --model new-model --out ../new.json
python -I -B -S compare_beats.py compare --sheet beats.json --before ../old.json --after ../new.json --out ../changes.json
```

## Does the model keep choosing the first gesture?

Append `--order-check` to `run` to repeat the batch with the order of choices reversed. This doubles the maximum request count. Gesture IDs, script and preferences remain fixed. `orderCheck.changes` lists changes in the selected ID. The `comparable` count excludes single-choice rows and pairs with a failed reply. The reverse run always comes second, so warmth or sampling variation can also matter. Use it to spot instability. The before/after comparison scores only the original order.

## Read the results

- `unwanted` counts gestures where the writer required stillness, out of `stillRequired`. `missed` counts stillness where a gesture was required, out of `motionRequired`. `different` means the selected motion missed the acceptable set. `unavailable` counts timeouts, busy workers and invalid replies separately from intentional stillness.
- `matched / total` retains every row. `gained` and `lost` count changes from incorrect to correct and vice versa. Inspect `changed` for individual beats. A change between acceptable options still scores. Provider errors preserve the denominator and produce exit code 2. A completed replay can include wrong choices.
- `firstMs` includes the first worker submission and wait. A server may already be warm. `p50Ms`, `p95Ms` and `maxMs` use whole milliseconds for all attempts, with nearest-rank quantiles. P95 is omitted below 20 beats. Compilation, provider startup and rendering are outside this interval.
- Comparison checks the sheet, probe, host and per-beat budget, which defaults to 3,500 ms. Record actual weight digests, hardware, competing work and warm-up policy independently. A reported model name cannot verify weights. This probe never animates a character or writes a save. Check movement range and clipping on the character rig.

The example illustrates a single writer's choices. Keep separate scenes out of model selection to measure release readiness in your own game.
