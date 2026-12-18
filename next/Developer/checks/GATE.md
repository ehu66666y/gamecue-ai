# Walk to the gate or stay put

[简体中文](GATE.zh-CN.md) · [Encoder guide](../autofit/ENCODER.md) · [Recorded data](gate_evidence.json)

Run from the Developer directory with Python 3.11+ and its standard library.

```powershell
python -X utf8 -I -B -S checks/gate_replay.py
```

This reads the capture and the bundled [gate recipe](../autofit/gate/recipe.json) and encoder files. It checks hashes, rebuilds calibration keys, matches the recorded choice digest against all 64 binary sequences and recounts errors and cache activity. No weights or executable tools are needed. Only a fresh run can check the learned artifact bytes and measure time again.

## One cache, five different files

| Fit command | Built | Reused | New vectors | Hits | Wall time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Empty cache, zh/F16 | 1 | 0 | 20 | 0 | 2,437 ms |
| Keep zh/F16, add four | 4 | 1 | 80 | 20 | 10,453 ms |
| Reverse all five, omit engine and runtime | 0 | 5 | 0 | 100 | 922 ms |

Each layout has its own SHA-256 and artifact seal in [`layouts`](gate_evidence.json). The two quantized files had distinct hashes from their F16 counterparts. They each needed fresh vectors, a classifier and calibration. The last command still read the GGUFs and checked the cache. The seals stayed unchanged for each layout.

## Where the courier waited

Each layout fitted 8 lines and calibrated on 6. Validation used the same **six public examples** across layouts after sealing. English scored 15/15 and Chinese 12/15. The three errors all came from “请往院门方向走。” The two English BGE variants and Nomic suggested `rest` instead of `approach`. No wrong active suggestion occurred. Those layouts also missed the Chinese action during calibration. These tiny, visible sets cannot establish blind accuracy.

| Layout | Validation | Chinese walk | Chinese block | English walk | English block |
| --- | ---: | ---: | ---: | ---: | ---: |
| zh/F16 | 6/6 | 1844 | 140 | 1844 | 125 |
| en/F16 | 5/6 | 1781 | 125 | 1797 | 141 |
| nomic/F16 | 5/6 | 2594 | 93 | 2407 | 94 |
| zh/Q4_K_M | 6/6 | 1375 | 94 | 1297 | 110 |
| en/Q8_0 | 5/6 | 1437 | 94 | 1469 | 109 |

The last four columns time 20 separate `predict` commands in milliseconds. Both walk requests repeat validation lines. Seven returned `approach` and three returned `rest/lowConfidence`. All ten blocked calls matched “先别” or “Not now” and returned `rest/halted` before inference. Each timing includes process startup. Unblocked calls also include model checks and a fresh CPU encoder session. These are single wall-clock observations, with no game loop or frame timing.

## Repeat with your own exact files

On Windows x64, set `GAMECUE_MODELS` to a local folder containing the five files named by `layouts.*.file`. Set `GODOT_CONSOLE` to the pinned Godot 4.8 console executable beside its main executable. Keep tools separate from weights. The full kit supplies `Tools/native`. In the source kit, substitute the matching native directory.

```powershell
python -X utf8 -I -B -S checks/gate_replay.py --recreate --models "$env:GAMECUE_MODELS" --engine "$env:GODOT_CONSOLE" --runtime Tools/native
```

No downloads. The script checks copies of all five files in fresh temporary storage before starting. A changed model hash stops the run. It uses two CPU threads and the captured Nomic mean-pooling profile with the prefix `classification: ` ending in one space. It compares the reports, artifact bytes against their seals, and all 20 suggestions and reasons. Differences fail the check. Timing can vary. Temporary copies and cache are removed on exit. The game remains responsible for confirmation, cancellation and movement.
