# Godot static observations at high density

[中文](README.zh-CN.md) · [API example](../../../docs/PERCEPTION.md#reusing-static-observations-in-godot) · [First study](../README.md) · [Raw batches](../../results/2026-12-14-catalog08/)

At 128 sightings and 32 anonymous cues per actor, eight actors took **31.720 ms P95 with ordinary dictionaries and 11.376 ms with prepared rows**. Each mode reproduced all 6,144 original observations byte for byte. Use the catalog for steady views. A moving observer can change every distance and alignment, making the setup work recur.

## Elapsed milliseconds per eight actors

Each cell gives P50 / P95 from 32 batches. P95 is the second slowest.

| Input per actor | Default | Catalog |
| --- | ---: | ---: |
| 0 | 0.479 / 0.765 | 0.527 / 0.725 |
| 8 | 1.774 / 2.689 | 1.067 / 1.275 |
| 32 | 5.986 / 9.302 | 2.515 / 3.176 |
| 128 | 24.236 / 32.607 | 8.913 / 10.769 |
| 128 + 32 cues | 23.197 / 31.720 | 8.682 / 11.376 |
| 128, shutters | 20.353 / 29.203 | 6.549 / 7.393 |
| 128, permission withdrawn | 19.454 / 27.970 | 5.667 / 6.182 |

In the 128 + 32 case, P95 for candidate selection, evidence construction and sampling changed from 2.341 / 13.145 / 17.530 ms to 0.919 / 2.275 / 8.238 ms. These percentiles are independent. Selection still scans the same slots. The total measures each batch end to end. Across all [24 states](../../results/2026-12-14-catalog08/summary.json), 128 of 768 default batches and zero catalog batches exceeded 1/60 s. The slowest catalog batch took 11.658 ms.

## Loading and memory

[Process measurements](../../results/2026-12-14-catalog08/metrics.json) separate parsing and indexing (178.842 ms default, 156.721 ms catalog) from preparing 65,536 immutable rows (782.379 ms) and releasing the originals (76.338 ms). Keeping both copies added **84.38 MiB**. Replacing the originals added **15.13 MiB**. Godot's static allocator peaked at 231.63 MiB since launch, including the temporary reference array used to separate these measurements. The incremental figures exclude the reference array. They measure Godot allocations, separate from process resident memory. Prepare a room during loading and retire rows at unload.

## What changed

The [frozen comparison](frozen.json) ran the [same Godot source](perception.gd.txt) in two fresh 64-bit Godot 4.8 headless processes, default first. The [driver](probe.gd) reused only immutable public rows. Both runs rebuilt each actor's live list, evidence, memory, signal advice and frame checks using the [original procedure and exclusions](../README.md#measurement-limits). Each process warmed four groups. No physics, renderer or model ran. One sequential comparison on one machine cannot predict game frame rates. Only the first study used a previously unseen case set.

The runner required exact equality with the [original actor table](../../results/2026-12-14-senses08/godot.actors.tsv) before storing its hash once per mode. Offline verification recomputes the oracle and scores the shared table, then checks the two batch tables, setup costs, input hashes, summary and seal. This retains the original occlusion, permission, generation, stale packet and malformed refresh checks without duplicating identical actor data.

## Reproduce

From the repository root with Python 3.11 or newer, run

```sh
python -I -B benchmarks/senses08/catalog/run_catalog.py --check
python -I -B benchmarks/senses08/catalog/test_catalog.py
```

To time another local pair using the archived code, use `python -I -B benchmarks/senses08/catalog/run_catalog.py --rerun`. It uses the local Godot 4.8 console binary or a path specified with `--godot`. Temporary files are removed after printing the result.
