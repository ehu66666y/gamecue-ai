# How much can a character see in a crowd?

[中文](README.zh-CN.md) · [Perception API](../../docs/PERCEPTION.md) · [Frozen cases](frozen.json) · [Measurements](../results/2026-12-14-senses08/)

This is the **original capture**. The [follow-up Godot comparison](catalog/README.md) measures the optional catalog for static rows, including its loading and memory costs.

**All 6,144 observations per runtime matched the independent oracle.** The high-density case exposed a separate cost. With eight actors each receiving 128 clear sightings and 32 anonymous cues, every Godot batch took longer than an entire 60 Hz frame. At eight sightings the measured Godot P95 was 2.712 ms. Start with a small local view and measure the rest of the game before increasing density.

![Batch timing in milliseconds on a logarithmic axis. The dashed line is 16.67 ms.](../results/2026-12-14-senses08/batch.svg)

## Elapsed time per eight actors

Each cell gives **P50 / P95 in ms** from 32 batches. The last column adds 32 anonymous cues per actor.

| Runtime | 0 items | 1 item | 8 items | 32 items | 128 items | 128 + 32 cues |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| .NET 10 | 0.012 / 0.033 | 0.015 / 0.023 | 0.031 / 0.050 | 0.098 / 0.144 | 0.350 / 0.491 | 0.318 / 0.467 |
| Unity Mono | 0.005 / 0.009 | 0.009 / 0.011 | 0.034 / 0.042 | 0.141 / 0.157 | 0.566 / 0.691 | 0.564 / 0.670 |
| Godot 4.8 | 0.436 / 0.676 | 0.555 / 0.867 | 1.710 / 2.712 | 5.693 / 8.863 | 22.189 / 31.686 | 22.118 / 29.557 |

For 128 + 32, Godot P95 was 1.400 ms selecting candidates, 12.062 ms constructing evidence and 20.146 ms sampling and checking the frame. Each percentile comes from its own distribution. The total uses each batch’s elapsed time from start to finish. At 60 Hz, 128 of 768 Godot batches exceeded 16.67 ms, covering all four cases with 128 sight events. The two managed runs had zero such batches. The .NET partial-occlusion case had a 14.571 ms maximum despite its 0.219 ms P95. [All 24 profiles and maxima](../results/2026-12-14-senses08/summary.json) are available.

## What was tested

- The development run uses a different seed and 32 actors. The held-out [generator](cases.py), inputs, expected outputs and source hashes were frozen before recording. Each of 256 actors visits 24 states in a procedural world of 256 rings with 256 stations each. An index selects one ring from 65,536 objects, then the host checks its 256 slots for an arc of 0–128 stations, shutters and group permissions. Only eight actors are timed together.
- [C#](Probe.cs) and [Godot](probe.gd) call the production perception implementations. A separate Python oracle walks positions on the ring and subtracts closed sectors and forbidden groups. Its case table specifies the expected advice. The scorer compares the complete 256-bit membership mask, identity checks, memory, advice, anonymous signal and current/previous proof status per actor. Agreement alone cannot pass.
- Dim sightings, directionless and competing sounds, inconsistent sights, four-tick recall and twelve-tick expiry test partial information. Other cases replay previously visible items after occlusion or permission withdrawal, change the generation, duplicate a live row, repeat the failed stamp and deliver a packet from a prior save epoch. Replaying old sightings is deliberate fault injection. Games should filter them at the source.
- Per runtime the oracle expected **86,745 visible item occurrences**. There were zero extra, missing, duplicate or wrong-generation identities. None of 57,895 occluded or revoked occurrences returned. No anonymous answer exposed an item. All 1,024 invalid inputs were rejected, including 256 old-epoch packets. All 256 malformed refreshes invalidated the previous proof. An out-of-order packet leaves the valid original frame current only at its own stamp.

## Measurement limits

Each driver warms four groups, resets its actor state and processes one group at a time on one thread. Elapsed microseconds cover indexed selection, evidence construction, `Sample`, signal advice and current-frame checks. World generation, loading, index creation, output and scoring are outside the timers. This discrete CPU model uses simulated blockers and excludes engine physics, rendering, model inference, gameplay effects and physical devices.

The [recorded platform](../results/2026-12-14-senses08/metadata.json) reported Windows build 26200, AMD Ryzen 9 9950X3D2 and 32 logical processors. .NET 10.0.16 and headless Godot 4.8 ran as 64-bit processes. Unity 2022.3.62f2c1 supplied 32-bit Mono 6.13.0. The editor and IL2CPP were never started. Nearest-rank P95 is the second slowest of 32 batches. One capture cannot establish a stable engine ranking or predict frame rate.

## Reproduce

From the repository root, verify every raw row, hash, summary and SVG with the Python 3.11+ standard library. The [replay wrapper](replay/replay.py) checks the archived source hashes, stages a temporary copy and calls the unchanged checker. `--tests` adds rejection tests for altered measurements, including identical errors made by all hosts. Running the original checker directly now detects the newer SDK.

```sh
python -I -B benchmarks/senses08/replay/replay.py --tests
```

To repeat the original measurement locally, use an existing .NET 10 SDK, Godot 4.8 and Unity 2022.3. Adjust the paths as needed. The wrapper prints the new results and removes its isolated temporary directory. The recorded measurements stay intact.

```powershell
python -I -B benchmarks/senses08/replay/replay.py --rerun --godot ".artifacts/godot-4.8/Godot_v4.8-stable_win64_console.exe" --editor "C:\Program Files\Unity 2022.3.62f2c1\Editor\Unity.exe"
```
