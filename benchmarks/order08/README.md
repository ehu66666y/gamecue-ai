# What does a second opinion cost?

[简体中文](README.zh-CN.md) · [Design](PROTOCOL.md) · [All 256 calls](../results/2026-12-14-order08/observations.jsonl) · [Recount and affected IDs](../results/2026-12-14-order08/summary.json)

**Do not enable agreement as an automatic switch.** On the cached HTTP path, asking again with a different option order removed 41 of 45 bad proposals but discarded **every one of the 12 correct targets**. Four bad proposals survived. Running both prompt paths on the same small model also left four mistakes. Keep the reviewer optional and the host in charge.

## A controlled change

Repeat the [original study](../providers08/README.md) on the same 64 synthetic prompts. Run the local GGUF and the cached loopback HTTP server twice each, with independent processes. A preserves the order. B moves the first option to the end and reassigns temporary IDs. Names, ranks and actions travel with the objects. If the original answer was c1, slot c3 now denotes that object. Repeating A changed **0/64** returned results on either path relative to the first study. That makes a useful local control, not a guarantee of deterministic output elsewhere.

| Mode | Exact / 64 | With fallback | Correct / 32 | Wrong target | Unwanted | On withdrawal / 8 | P95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direct A | 33 | 34 | 15 | 2 | 5 | 0 | 629.362 |
| Direct B | 33 | 33 | 15 | 0 | 7 | 0 | 640.315 |
| HTTP A | 12 | 18 | 12 | 19 | 26 | 2 | 494.102 |
| HTTP B | 9 | 15 | 9 | 22 | 26 | 2 | 487.591 |

| Pair | Changed / 64 | Same slot, new object | Right both times | Retained wrong | Lost targets | Fixed / lost exact | Paired P95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direct A + B | 14 | 0 | 12 | 4 | 3 | 2 / 3 | 1250.537 |
| HTTP A + B | 53 | 48 | 0 | 4 | 12 | 12 / 12 | 960.630 |
| Direct A + HTTP A | 46 | — | 7 | 4 | 8 | 0 / 14 | 1106.314 |

“Exact” requires a usable model response. The next column credits a correct abstention even on local fallback. The withdrawal column is part of unwanted previews. Changed means a different decision or target after undoing the permutation. Of 57 HTTP previews per order, 51 picked slot two in A and 52 picked it in B. **48** choices kept the same physical slot while selecting a different object. This experiment changes both order and temporary identifiers. It cannot distinguish preference for a position from preference for the spelling of its ID.

## An offline policy, no second request at runtime

For each pair, both responses must propose the same object to keep a preview. Abstention or failure wins. Other conflicts ask for clarification. Relative to the first column's left arm, the rule changed 0, 2 and 0 withdrawal decisions respectively. None of the three pairings retained a preview on the eight withdrawals. They matched **32, 12 and 19** of the 64 references respectively. Fewer errors alone would reward doing nothing.

Client times include local fallbacks. The last column sums the two measured client times **per turn**, then takes the nearest-rank P95. It estimates serial work without modeling parallel contention, cold starts or a real scheduler. This is a diagnostic replay on one CPU setup, with the same 0.5B weights and different prompt formats. It measures neither independent large models nor real player behavior. No proposal ran in a game.

```sh
python -I -B -S benchmarks/order08/check.py --check
```

The checker verifies the protocol, capture program, scoring helpers and recordings without loading a model. The original records use physical slot IDs. The [developer recorder](../../tools/gamecue_review/record.py) instead restores the IDs before writing so that ordinary comparisons can use [qualify.py](../../tools/gamecue_review/qualify.py) directly. Do not feed these raw B rows into that command.
